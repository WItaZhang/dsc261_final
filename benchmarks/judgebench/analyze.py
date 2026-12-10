"""Analyze saved judgments without modifying the inputs.

    python analyze.py records/deepseek-flash --output /tmp/judgebench-analysis

All intervals are 95% percentile bootstrap CIs, resampling *questions* (not
pairs): the same question can back two pairs (GPT-4o's and Claude's), so pairs
are not independent. Every comparison is paired (same pairs under both conditions).
An unparseable verdict counts as wrong and as inconsistent.
"""
import argparse
import datetime as dt
import itertools
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from common import load_pairs
from pricing import PEAK, cost_usd, is_peak

DOMAINS = ["knowledge", "reasoning", "mathematics", "coding"]


class Boot:
    """Cluster bootstrap for ratio-of-sums statistics (means are the special case den=1)."""

    def __init__(self, clusters, n_boot=2000, seed=0):
        codes, _ = pd.factorize(np.asarray(clusters))
        self.codes, self.k = codes, codes.max() + 1
        rng = np.random.default_rng(seed)
        # W[b, c] = how many times cluster c is drawn in bootstrap replicate b
        self.W = rng.multinomial(self.k, np.full(self.k, 1 / self.k), size=n_boot).astype(float)

    def _sums(self, x):
        return np.bincount(self.codes, weights=x, minlength=self.k)

    def ratio(self, num, den):
        """Point estimate and CI of sum(num)/sum(den)."""
        num, den = np.asarray(num, float), np.asarray(den, float)
        with np.errstate(invalid="ignore", divide="ignore"):
            point = num.sum() / den.sum() if den.sum() else np.nan
            reps = (self.W @ self._sums(num)) / (self.W @ self._sums(den))
        lo, hi = np.nanpercentile(reps, [2.5, 97.5]) if np.isfinite(reps).any() else (np.nan, np.nan)
        return point, lo, hi

    def mean(self, x, mask):
        return self.ratio(np.where(mask, x, 0.0), mask)

    def diff(self, x, y, mask):
        """Paired difference of means, mean(x - y) over mask."""
        return self.mean(np.asarray(x, float) - np.asarray(y, float), mask)


def fmt(t, pct=True, signed=False):
    p, lo, hi = t
    if not np.isfinite(p):
        return "n/a"
    s = 100 if pct else 1
    sign = "+" if signed else ""
    return f"{p*s:{sign}.1f} [{lo*s:{sign}.1f}, {hi*s:{sign}.1f}]"


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def main(args):
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    path = os.path.join(args.run_dir, "judgments.jsonl")
    J = pd.read_json(path, lines=True)
    J = J.drop_duplicates(["pair_id", "prompt", "order", "rep"], keep="last")
    prompts = [p for p in ["direct", "reasoning_first", "concise"] if p in set(J["prompt"])]
    has_rep = (J["rep"] == 1).any()

    meta = pd.DataFrame(load_pairs(args.data_dir))[
        ["pair_id", "label", "domain", "response_model", "question_id"]]

    # keep only pairs that have every planned cell, so all comparisons are paired
    cells = [(p, "orig", 0) for p in prompts] + [(p, "swap", 0) for p in prompts]
    if has_rep:
        cells += [(p, "orig", 1) for p in prompts]
    J["cell"] = list(zip(J["prompt"], J["order"], J["rep"]))
    J = J[J["cell"].isin(cells)]
    D = J.pivot(index="pair_id", columns="cell", values="decision")
    S = J.pivot(index="pair_id", columns="cell", values="slot")
    n_cells = J.groupby("pair_id")["cell"].nunique()
    complete = n_cells.index[n_cells == len(cells)]
    meta = meta[meta.pair_id.isin(complete)].reset_index(drop=True)
    D, S = D.loc[meta.pair_id], S.loc[meta.pair_id]
    n = len(meta)
    n_seen = J.pair_id.nunique()
    label = meta["label"].to_numpy()

    def dec(p, o, r):
        return D[(p, o, r)].to_numpy(dtype=object)

    def valid(a):
        return np.array([x in ("A>B", "B>A") for x in a])

    def same(a, b):  # agree only if both verdicts are valid
        return (valid(a) & valid(b) & (a == b)).astype(float)

    boot = Boot(meta["question_id"], n_boot=args.n_boot, seed=args.seed)
    ALL = np.ones(n, bool)
    scopes = [("ALL", ALL)] + [(d, (meta.domain == d).to_numpy()) for d in DOMAINS]
    by_model = [(m.split("-2024")[0] + " pairs", (meta.response_model == m).to_numpy())
                for m in sorted(meta.response_model.unique())]

    c_orig = {p: (dec(p, "orig", 0) == label).astype(float) for p in prompts}
    c_swap = {p: (dec(p, "swap", 0) == label).astype(float) for p in prompts}
    c_avg = {p: (c_orig[p] + c_swap[p]) / 2 for p in prompts}
    both = {p: c_orig[p] * c_swap[p] for p in prompts}
    cons = {p: same(dec(p, "orig", 0), dec(p, "swap", 0)) for p in prompts}

    out = [f"# JudgeBench results: {os.path.basename(os.path.normpath(args.run_dir))}", ""]
    out.append(f"{n} pairs with complete judgments"
               + (f" (of {n_seen} seen; incomplete pairs dropped)" if n_seen != n else "")
               + f", {boot.k} unique questions. Values are % with 95% cluster-bootstrap CIs "
                 f"({args.n_boot} resamples over questions).")

    # ---------------- 1. accuracy
    rows = []
    for p in prompts:
        for name, m in scopes + by_model:
            if not m.any():
                continue
            rows.append({"prompt": p, "subset": name, "n": int(m.sum()),
                         "acc (orig order)": fmt(boot.mean(c_orig[p], m)),
                         "acc (swapped)": fmt(boot.mean(c_swap[p], m)),
                         "acc (mean of orders)": fmt(boot.mean(c_avg[p], m)),
                         "correct in both orders": fmt(boot.mean(both[p], m))})
    T1 = pd.DataFrame(rows)
    out += ["", "## 1. Accuracy against correctness labels (RQ1)", "",
            "Chance is 50. \"Correct in both orders\" is the strict JudgeBench-style score.", "",
            md_table(T1)]

    # ---------------- 2. position
    rows = []
    legacy_rows = []
    for p in prompts:
        so, ss = S[(p, "orig", 0)].to_numpy(dtype=object), S[(p, "swap", 0)].to_numpy(dtype=object)
        first = (so == "first").astype(float) + (ss == "first").astype(float)
        # Explicit membership avoids pandas-version-dependent None/NaN handling.
        nvalid = np.isin(so, ("first", "second")).astype(float) + np.isin(ss, ("first", "second")).astype(float)
        for name, m in scopes:
            if not m.any():
                continue
            row = {"prompt": p, "subset": name, "n": int(m.sum()),
                         "picks first slot": fmt(boot.ratio(first * m, nvalid * m)),
                         "same winner after swap": fmt(boot.mean(cons[p], m)),
                         "both correct": f"{100*both[p][m].mean():.1f}",
                         "both wrong": f"{100*((1-c_orig[p])*(1-c_swap[p])*cons[p])[m].mean():.1f}",
                         "flipped": f"{100*(1-cons[p])[m].mean():.1f}"}
            rows.append(row)
            # Reconstruct the released table's all-presentation denominator,
            # including invalid verdicts as not-first, for transparent comparison.
            legacy_rows.append(dict(row, **{"picks first slot": fmt(boot.ratio(first * m, 2 * m))}))
    valid_position = pd.DataFrame(rows)
    T2 = pd.DataFrame(legacy_rows)
    out += ["", "## 2. Position: original vs. swapped order (RQ2)", "",
            "First-slot shares use all presentations in the denominator, preserving the released "
            "definition: invalid verdicts are not first-slot choices. The separate valid-only diagnostic "
            "conditions on parseable first/second choices. Invalid verdicts remain wrong and inconsistent.",
            "", md_table(T2)]

    # Keep the full question-cluster resampling population. Each replicate
    # recomputes both the number correct and the number consistent; do not
    # bootstrap a prefiltered list as if its denominator were fixed.
    rows = []
    for p in prompts:
        point, low, high = boot.ratio(both[p], cons[p])
        rows.append({"prompt": p, "pairs": n,
                     "consistent_pairs": int(cons[p].sum()),
                     "correct_both_orders": int(both[p].sum()),
                     "wrong_both_orders": int((cons[p] - both[p]).sum()),
                     "accuracy": point, "ci95_low": low, "ci95_high": high})
    conditional = pd.DataFrame(rows)
    out += ["", "### Accuracy conditional on agreement across orders", "",
            "Fractions and 95% question-cluster bootstrap intervals; both numerator and "
            "denominator are recomputed in each of the same bootstrap replicates used above.",
            "", md_table(conditional)]

    # ---------------- 3. prompt effects
    rows = []
    for p, q in itertools.combinations(prompts, 2):
        agree_o = same(dec(p, "orig", 0), dec(q, "orig", 0))
        agree_s = same(dec(p, "swap", 0), dec(q, "swap", 0))
        for name, m in scopes:
            if not m.any():
                continue
            rows.append({"comparison": f"{p} - {q}", "subset": name, "n": int(m.sum()),
                         "accuracy difference (pp)": fmt(boot.diff(c_avg[p], c_avg[q], m), signed=True),
                         "same verdict": fmt(boot.mean((agree_o + agree_s) / 2, m))})
    T3 = pd.DataFrame(rows)
    out += ["", "## 3. Prompt sensitivity (RQ2)", "",
            "Accuracy difference is paired and averaged over both orders; a CI excluding 0 "
            "is a real prompt effect. \"Same verdict\" is how often the two prompts pick the "
            "same response for the same pair in the same order.", "", md_table(T3)]
    if len(prompts) == 3:
        d3 = [dec(p, "orig", 0) for p in prompts]
        all3 = same(d3[0], d3[1]) * same(d3[1], d3[2])
        out += ["", f"All three prompts give the same verdict (orig order): {fmt(boot.mean(all3, ALL))}"]

    # ---------------- 4. noise floor
    T4 = None
    if has_rep:
        rows = []
        rep_flip = {p: 1 - same(dec(p, "orig", 0), dec(p, "orig", 1)) for p in prompts}
        for p in prompts:
            swap_flip = 1 - cons[p]
            rows.append({"perturbation": f"swap order ({p})",
                         "verdict changes": fmt(boot.mean(swap_flip, ALL)),
                         "identical rerun changes": fmt(boot.mean(rep_flip[p], ALL)),
                         "excess over rerun (pp)": fmt(boot.diff(swap_flip, rep_flip[p], ALL), signed=True)})
        for p, q in itertools.combinations(prompts, 2):
            pf = 1 - same(dec(p, "orig", 0), dec(q, "orig", 0))
            base = (rep_flip[p] + rep_flip[q]) / 2
            rows.append({"perturbation": f"change prompt ({p} -> {q})",
                         "verdict changes": fmt(boot.mean(pf, ALL)),
                         "identical rerun changes": fmt(boot.mean(base, ALL)),
                         "excess over rerun (pp)": fmt(boot.diff(pf, base, ALL), signed=True)})
        T4 = pd.DataFrame(rows)
        out += ["", "## 4. Perturbation effects vs. the rerun noise floor", "",
                "How often the winner changes under each perturbation, against how often it "
                "changes when the identical request is simply sent again.", "", md_table(T4)]

    # ---------------- 5. bookkeeping
    bad = J[J["slot"].isna()].groupby("prompt").size().reindex(prompts, fill_value=0)
    tot = J.groupby("prompt").size().reindex(prompts, fill_value=0)
    out += ["", "## 5. Bookkeeping", "",
            "Unparseable verdicts: " + ", ".join(f"{p} {bad[p]}/{tot[p]}" for p in prompts)]
    if "finish_reason" in J and (J["finish_reason"] == "length").any():
        out.append(f"Truncated by max_tokens: {(J['finish_reason'] == 'length').sum()} calls")
    if "usage" in J and J["usage"].notna().any():
        U = J[J["usage"].notna()]
        pt = U["usage"].map(lambda u: u.get("prompt_tokens", 0))
        hit = U["usage"].map(lambda u: u.get("prompt_cache_hit_tokens", 0) or 0)
        ct = U["usage"].map(lambda u: u.get("completion_tokens", 0))
        model = U["judge_model"].iloc[0]
        line = (f"Tokens billed: {pt.sum():,} input ({hit.sum():,} cache hits), {ct.sum():,} output "
                f"over {len(U):,} calls.")
        if model in PEAK:
            peak = pd.to_datetime(U["time_utc"], utc=True).map(lambda t: is_peak(t.to_pydatetime()))
            cost = sum(cost_usd(model, h, p_ - h, c, pk) for h, p_, c, pk in zip(hit, pt, ct, peak))
            line += f" Cost at list price: ${cost:.2f} ({100*peak.mean():.0f}% of calls in peak hours)."
        out.append(line)
        per = U.assign(pt=pt, ct=ct).groupby("prompt")[["pt", "ct"]].mean().round(0)
        out.append("Mean tokens per call (input / output): "
                   + ", ".join(f"{p} {per.loc[p,'pt']:.0f} / {per.loc[p,'ct']:.0f}" for p in per.index))

    with open(output / "summary.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    for name, T in [("accuracy", T1), ("position", T2), ("prompt_effects", T3),
                    ("noise_floor", T4), ("consistent_only", conditional),
                    ("position_valid_only", valid_position)]:
        if T is not None:
            T.to_csv(output / f"{name}.csv", index=False)
    print("\n".join(out))
    return {"pairs": n, "questions": int(boot.k), "calls": len(J),
            "prompts": {p: {"accuracy": float(c_avg[p].mean()),
                             "both_orders_accuracy": float(both[p].mean()),
                             "consistent_pairs": int(cons[p].sum()),
                             "correct_both_orders": int(both[p].sum()),
                             "wrong_both_orders": int((cons[p] - both[p]).sum()),
                             "unparseable": int(bad[p])} for p in prompts}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--output", required=True, help="Directory for regenerated reports; inputs are never overwritten.")
    ap.add_argument("--data-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    main(ap.parse_args())
