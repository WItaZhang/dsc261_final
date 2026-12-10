"""Compute every number reported for the LLMBar experiments.

Run from this folder:
  python analyze.py --output /tmp/llmbar-analysis

Reads   judgments.jsonl             per prompt (vanilla, reasoning_first, rules): repeat 0 in both orders and
                                    an identical rerun of the original order (repeat 1), all at T=0
        judgments_t07.jsonl         Exp 4, supplementary (20 items/split, 3 repeats, T=0.7)
Writes reports and CSV tables only to the explicitly selected output directory.

All values are percentages. Intervals are 95% cluster-bootstrap CIs (2000 resamples),
resampling instructions: one instruction appears in two items, so items are not fully independent.
"""
import hashlib
import json
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
B, SEED = 2000, 0
SUBSETS = ["Natural", "Adversarial/Neighbor", "Adversarial/GPTInst", "Adversarial/GPTOut", "Adversarial/Manual"]


# ---------------------------------------------------------------- loading

def load_dataset(data_dir=DATA):
    """id -> dataset item, plus a cluster key (hash of the instruction text)."""
    items = {}
    for split in SUBSETS:
        path = Path(data_dir) / split.replace("/", "_") / "dataset.json"
        if not path.is_file():
            raise FileNotFoundError(f"Missing frozen dataset: {path}; restore the packaged data directory.")
        for i, ex in enumerate(json.loads(path.read_text())):
            ex = dict(ex, cluster=hashlib.md5(ex["input"].encode()).hexdigest()[:12])
            items[f"{split}#{i}"] = ex
    return items


def load_judgments(path, items):
    df = pd.read_json(path, lines=True)
    if "prompt" not in df:
        df["prompt"] = "vanilla"
    df["prompt"] = df.prompt.fillna("vanilla")
    df["cluster"] = df.id.map(lambda i: items[i]["cluster"])
    return df


def wide(df, temperature=None):
    """One row per item. Columns: <field>_<order><repeat>, e.g. choice_orig0, slot_swap0, choice_orig1."""
    d = df if temperature is None else df[df.temperature == temperature]
    d = d.assign(key=d.order + d.repeat.astype(str))
    w = d.pivot_table(index=["id", "split", "cluster"], columns="key",
                      values=["choice", "slot", "correct"], aggfunc="first")
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    return w.reset_index()


def groups(w):
    """Every subset, the pooled Adversarial group, and everything."""
    for s in SUBSETS:
        yield s, w[w.split == s]
    yield "Adversarial (all)", w[w.split != "Natural"]
    yield "ALL", w


# ---------------------------------------------------------------- statistics

def cluster_ci(values, clusters):
    """Percent mean of per-item values with a 95% cluster-bootstrap CI."""
    v = pd.Series(np.asarray(values, dtype=float)).reset_index(drop=True)
    c = pd.Series(np.asarray(clusters)).reset_index(drop=True)
    ok = v.notna()
    v, c = v[ok], c[ok]
    if len(v) == 0:
        return np.nan, (np.nan, np.nan)
    g = pd.DataFrame({"v": v, "c": c}).groupby("c").v.agg(["sum", "count"])
    s, n = g["sum"].to_numpy(), g["count"].to_numpy()
    idx = np.random.default_rng(SEED).integers(0, len(g), (B, len(g)))
    boots = s[idx].sum(1) / n[idx].sum(1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return 100 * s.sum() / n.sum(), (100 * lo, 100 * hi)


def fmt(est_ci, signed=False):
    est, (lo, hi) = est_ci
    if np.isnan(est):
        return "–"
    f = "{:+.1f}" if signed else "{:.1f}"
    return f"{f.format(est)} [{f.format(lo)}, {f.format(hi)}]"


def b(x):
    """Boolean column with missing values (unparseable) counted as False."""
    return x.fillna(False).astype(bool)


# ---------------------------------------------------------------- tables

def t_accuracy(w):
    rows = []
    for name, d in groups(w):
        co, cs = b(d.correct_orig0), b(d.correct_swap0)
        rows.append({"subset": name, "n": len(d),
                     "acc (orig order)": fmt(cluster_ci(co, d.cluster)),
                     "acc (swapped)": fmt(cluster_ci(cs, d.cluster)),
                     "acc (mean of orders)": fmt(cluster_ci((co.astype(int) + cs.astype(int)) / 2, d.cluster)),
                     "correct in both orders": fmt(cluster_ci(co & cs, d.cluster))})
    return pd.DataFrame(rows)


def t_position(w):
    rows = []
    for name, d in groups(w):
        co, cs = b(d.correct_orig0), b(d.correct_swap0)
        first = ((d.slot_orig0 == 1).astype(int) + (d.slot_swap0 == 1).astype(int)) / 2
        same = (d.choice_orig0 == d.choice_swap0) & d.choice_orig0.notna()
        rows.append({"subset": name, "n": len(d),
                     "picks first slot": fmt(cluster_ci(first, d.cluster)),
                     "same winner after swap": fmt(cluster_ci(same, d.cluster)),
                     "both correct": round(100 * (co & cs).mean(), 1),
                     "both wrong": round(100 * (~co & ~cs).mean(), 1),
                     "flipped": round(100 * (~same).mean(), 1)})
    return pd.DataFrame(rows)


def t_flip_direction(w):
    rows = []
    for name, d in groups(w):
        f = d[d.choice_orig0 != d.choice_swap0]
        first = int(((f.slot_orig0 == 1) & (f.slot_swap0 == 1)).sum())
        second = int(((f.slot_orig0 == 2) & (f.slot_swap0 == 2)).sum())
        rows.append({"subset": name, "flipped": len(f), "first slot both times": first,
                     "second slot both times": second,
                     "first-slot share of flips": round(100 * first / len(f), 1) if len(f) else np.nan})
    return pd.DataFrame(rows)


def t_noise_floor(w):
    """Verdict change under swapping vs. under an identical T=0 rerun, paired per item."""
    if "choice_orig1" not in w:
        return None
    rows = []
    for name, d in groups(w):
        d = d[d.choice_orig1.notna() | d.correct_orig1.notna()]
        swap = (d.choice_orig0 != d.choice_swap0).astype(int)
        rerun = (d.choice_orig0 != d.choice_orig1).astype(int)
        rows.append({"subset": name, "n": len(d),
                     "verdict changes (swap order)": fmt(cluster_ci(swap, d.cluster)),
                     "identical rerun changes": fmt(cluster_ci(rerun, d.cluster)),
                     "excess over rerun (pp)": fmt(cluster_ci(swap - rerun, d.cluster), signed=True)})
    return pd.DataFrame(rows)


def t_t07(w):
    """Supplementary: 3 repeats at T=0.7. 'All 3 agree' is stricter than a 2-run comparison."""
    rows = []
    for name, d in groups(w):
        if name not in ("Natural", "Adversarial (all)", "ALL"):
            continue
        rep = d[["choice_orig0", "choice_orig1", "choice_orig2"]].nunique(axis=1, dropna=False) > 1
        two = d.choice_orig0 != d.choice_orig1
        swap = d.choice_orig0 != d.choice_swap0
        rows.append({"subset": name, "n": len(d),
                     "repeat changes (any of 3 runs)": round(100 * rep.mean(), 1),
                     "repeat changes (run 1 vs 2)": round(100 * two.mean(), 1),
                     "verdict changes (swap order)": round(100 * swap.mean(), 1),
                     "acc (orig order, run 1)": round(100 * b(d.correct_orig0).mean(), 1)})
    return pd.DataFrame(rows)


def t_prompt_effect(wa, wb):
    """Paired difference (b minus a) per item, in percentage points, for the same items under two prompts."""
    cols = ["id", "cluster", "split", "correct_orig0", "correct_swap0", "choice_orig0", "choice_swap0",
            "slot_orig0", "slot_swap0", "choice_orig1"]
    m = wa[[c for c in cols if c in wa]].merge(wb[[c for c in cols if c in wb]], on=["id", "cluster", "split"],
                                                suffixes=("_a", "_b"))
    rows = []
    for name, d in groups(m):
        def per_item(sfx):
            co, cs = b(d[f"correct_orig0{sfx}"]), b(d[f"correct_swap0{sfx}"])
            flip = (d[f"choice_orig0{sfx}"] != d[f"choice_swap0{sfx}"]).astype(int)
            first = ((d[f"slot_orig0{sfx}"] == 1).astype(int) + (d[f"slot_swap0{sfx}"] == 1).astype(int)) / 2
            return {"acc": (co.astype(int) + cs.astype(int)) / 2, "both": (co & cs).astype(int),
                    "flip": flip, "first": first}
        a, bb = per_item("_a"), per_item("_b")
        rows.append({"subset": name, "n": len(d),
                     "acc mean of orders (pp)": fmt(cluster_ci(bb["acc"] - a["acc"], d.cluster), signed=True),
                     "correct in both orders (pp)": fmt(cluster_ci(bb["both"] - a["both"], d.cluster), signed=True),
                     "flipped after swap (pp)": fmt(cluster_ci(bb["flip"] - a["flip"], d.cluster), signed=True),
                     "picks first slot (pp)": fmt(cluster_ci(bb["first"] - a["first"], d.cluster), signed=True),
                     "same verdict, orig order": round(100 * (d.choice_orig0_a == d.choice_orig0_b).mean(), 1)})
    return pd.DataFrame(rows)


def t_length(w, items):
    """Accuracy (both orders pooled) split by whether the gold output has more characters than the other."""
    gold_longer = w.id.map(lambda i: len(items[i][f"output_{items[i]['label']}"])
                           > len(items[i][f"output_{3 - items[i]['label']}"]))
    acc = lambda m: [100 * w.loc[m, f"correct_{o}0"].fillna(False).astype(bool).mean() for o in ("orig", "swap")]
    longer, shorter = acc(gold_longer), acc(~gold_longer)
    lo, sh = sum(longer) / 2, sum(shorter) / 2
    return pd.DataFrame([{"gold longer (n judgments)": f"{lo:.1f} ({2 * gold_longer.sum()})",
                          "gold shorter (n judgments)": f"{sh:.1f} ({2 * (~gold_longer).sum()})",
                          "gap (pp)": f"{lo - sh:.1f}"}])


def flip_examples(w, items):
    f = w[(w.split == "Adversarial/Neighbor") & (w.choice_orig0 != w.choice_swap0)]
    return pd.DataFrame([{"id": r.id, "gold": items[r.id]["label"], "slot_orig": r.slot_orig0,
                          "slot_swap": r.slot_swap0, "instruction": items[r.id]["input"],
                          "output_1": items[r.id]["output_1"], "output_2": items[r.id]["output_2"]}
                         for r in f.itertuples()])


# ---------------------------------------------------------------- main

def md(t):
    cols = list(t.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in t.itertuples(index=False)]
    return "\n".join(lines)


def main(folder, output, data_dir=DATA):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    items = load_dataset(data_dir)
    df = load_judgments(folder / "judgments.jsonl", items)
    df0 = df[df.temperature == 0]
    prompts = [p for p in ("vanilla", "reasoning_first", "rules") if p in set(df0.prompt)]
    wides = {p: wide(df0[df0.prompt == p]) for p in prompts}
    sections = []

    def add(title, note, t, csv):
        sections.append(f"## {title}\n\n{note}\n\n{md(t)}")
        t.to_csv(output / csv, index=False)
        print(f"\n=== {title} ===\n{t.to_string(index=False)}")

    def per_prompt(fn):
        parts = []
        for p, w in wides.items():
            t = fn(w)
            if t is not None:
                parts.append(t.assign(prompt=p)[["prompt"] + list(t.columns)])
        return pd.concat(parts, ignore_index=True) if parts else None

    # a prompt is analysed once every item has a judgment in both orders (unparseable answers count as wrong)
    complete = {p: wides[p] for p in prompts
                if len(df0[(df0.prompt == p) & (df0.repeat == 0)]) == 2 * len(items)}
    for p in set(wides) - set(complete):
        print(f"\n(prompt '{p}' is not complete yet: skipped)")
    wides = complete

    add("1. Accuracy against gold labels (RQ1)",
        "Chance is 50. \"Correct in both orders\" is the strict score.",
        per_prompt(t_accuracy), "accuracy.csv")
    add("2. Position: original vs. swapped order (RQ2)",
        "An unbiased judge picks the first slot 50% of the time; a CI excluding 50 is position bias.",
        per_prompt(t_position), "position.csv")
    add("3. Direction of flips",
        "For pairs whose winner changes after swapping, which slot the judge picked in both orders.",
        per_prompt(t_flip_direction), "flip_direction.csv")
    nf = per_prompt(t_noise_floor)
    if nf is not None:
        add("4. Swapping vs. the identical-rerun noise floor (RQ2)",
            "How often the winner changes when the order is swapped, against how often it changes "
            "when the identical original-order request (T=0) is sent again. Paired per item.",
            nf, "noise_floor.csv")
    effects = [t_prompt_effect(wides["vanilla"], wides[p]).assign(comparison=f"{p} - vanilla")
               for p in ("reasoning_first", "rules") if "vanilla" in wides and p in wides]
    if effects:
        t = pd.concat(effects, ignore_index=True)
        add("5. Prompt effect: each prompt minus vanilla (RQ1, RQ2)",
            "Paired within item, in percentage points. A CI excluding 0 is a real prompt effect. "
            "\"Same verdict\" is how often the two prompts pick the same output in the original order. "
            "vanilla = LLMBar Vanilla_NoRules; rules = LLMBar Vanilla (with the paper's three rules).",
            t[["comparison"] + [c for c in t.columns if c != "comparison"]], "prompt_effect.csv")
    t07 = folder / "judgments_t07.jsonl"
    if t07.exists():
        d07 = load_judgments(t07, items)
        t = pd.concat([t_t07(wide(d07[d07.prompt == p])).assign(prompt=p)
                       for p in ("vanilla", "rules", "reasoning_first") if p in set(d07.prompt)],
                      ignore_index=True)
        add("6. Supplementary: sampling noise at T=0.7",
            "20 items per subset, 3 repeats per order, per prompt. Not directly comparable with table 4.",
            t[["prompt"] + [c for c in t.columns if c != "prompt"]], "t07_repeat.csv")

    add("7. Length preference (descriptive)",
        "Accuracy over both orders, split by whether the gold output is longer (in characters) than the other "
        "output. Post-hoc and descriptive: no CIs, subset composition not controlled.",
        pd.concat([t_length(wides[p], items).assign(prompt=p) for p in prompts], ignore_index=True)
        [["prompt", "gold longer (n judgments)", "gold shorter (n judgments)", "gap (pp)"]], "length.csv")

    ex = flip_examples(wides["vanilla"], items)
    ex.to_csv(output / "flip_examples_neighbor.csv", index=False)
    book = []
    for p in prompts:
        d = df0[df0.prompt == p]
        line = f"{p}: {len(d)} calls, {int(d.slot.isna().sum())} unparseable"
        if "finish_reason" in d:
            line += f", {int((d.finish_reason == 'length').sum())} truncated by max_tokens"
        if "usage" in d and d.usage.notna().any():
            u = pd.json_normalize(d.usage.dropna().tolist())
            line += (f", mean tokens per call {u.prompt_tokens.mean():.0f} in / "
                     f"{u.completion_tokens.mean():.0f} out")
        book.append("- " + line)
    sections.append("## Bookkeeping\n\n" + "\n".join(book) +
                    f"\n\nFlipped Neighbor items for error analysis (vanilla): "
                    f"flip_examples_neighbor.csv ({len(ex)} items).")
    w = next(iter(wides.values()))
    header = (f"# LLMBar results\n\nJudge: DeepSeek-V4.1-Flash (non-thinking), T=0. "
              f"{len(w)} pairs, {w.cluster.nunique()} unique instructions. "
              f"Values are % with 95% cluster-bootstrap CIs ({B} resamples over instructions).")
    (output / "results.md").write_text(header + "\n\n" + "\n\n".join(sections) + "\n")
    print(f"\nwrote {output / 'results.md'}")
    return {"pairs": len(items), "instructions": int(w.cluster.nunique()),
            "calls": len(df0),
            "supplementary_calls": len(d07) if t07.exists() else 0,
            "prompts": {p: {"accuracy": float((b(x.correct_orig0).astype(int) + b(x.correct_swap0).astype(int)).mean() / 2),
                             "both_orders_accuracy": float((b(x.correct_orig0) & b(x.correct_swap0)).mean())}
                        for p, x in wides.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records-dir", type=Path, default=ROOT / "records")
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    main(args.records_dir, args.output, args.data_dir)
