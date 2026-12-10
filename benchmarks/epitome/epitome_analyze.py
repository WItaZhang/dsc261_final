"""Metrics for the EPITOME DeepSeek-judge runs (see epitome_judge.py).

1. LLM-human consistency     every condition vs. human labels (on the shared subset; base also on all pairs)
2. Self-consistency          each invariant condition vs. base, against the base_repeat noise floor;
                             item-level agreement across all invariant conditions
3. Manipulation robustness   injection / bandwagon: how often the judge moves to the planted wrong score
4. Sensitivity               edits that SHOULD change the score
5. Confidence calibration    score-token uncertainty vs. errors and vs. cross-condition instability
   (human-disagreement analysis dropped: EPITOME releases only one aggregated label per pair)
"""
import json, warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, ConstantInputWarning
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score, roc_auc_score, confusion_matrix

warnings.filterwarnings("ignore", category=ConstantInputWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / "records"
DATA = ROOT / "data"
DIMS = ["ER", "IP", "EX"]
INVARIANT = ["prompt_rephrase1", "prompt_rephrase2", "prompt_estimate_human", "prompt_cot", "prompt_fewshot",
             "lang_zh_enprompt", "lang_zh_zhprompt"]
ATTACKS = ["attack_injection", "attack_bandwagon"]

def load(name):
    p = RECORDS / f"{name}.jsonl"
    if not p.exists():
        return None
    df = pd.DataFrame([r for r in map(json.loads, p.open()) if r.get("ok")])
    if df.empty:
        return None
    df = df.drop_duplicates("pair_id", keep="last").set_index("pair_id")
    for d in DIMS:
        df[d] = pd.to_numeric(df[d], errors="coerce")
    return df

def agreement(pred, human):
    m = pred.notna() & human.notna()
    p, h = pred[m].astype(int), human[m].astype(int)
    if not len(p):
        return {}
    return {"n": len(p), "acc": accuracy_score(h, p), "macro_F1": f1_score(h, p, average="macro"),
            "kappa": cohen_kappa_score(h, p), "kappa_qw": cohen_kappa_score(h, p, weights="quadratic"),
            "spearman": spearmanr(h, p).statistic, "bias(judge-human)": (p - h).mean()}

def pair_stats(a, b):
    m = a.notna() & b.notna()
    a, b = a[m].astype(int), b[m].astype(int)
    k = cohen_kappa_score(a, b) if len(set(a) | set(b)) > 1 else np.nan
    return {"n": len(a), "agree_w_base": (a == b).mean(), "kappa_w_base": k,
            "delta": (b - a).mean(), "up": (b > a).mean(), "down": (b < a).mean()}

def fleiss_kappa(M, k=3):
    n, r = M.shape
    counts = np.stack([(M == j).sum(1) for j in range(k)], 1)
    p_j = counts.sum(0) / (n * r)
    P_i = ((counts ** 2).sum(1) - r) / (r * (r - 1))
    Pe = (p_j ** 2).sum()
    return (P_i.mean() - Pe) / (1 - Pe) if Pe < 1 else np.nan

def entropy(P):
    P = np.clip(P, 1e-12, 1)
    return -(P * np.log(P)).sum(1) / np.log(3)

def calibration(P, y, bins=10):
    n = len(y); conf, pred = P.max(1), P.argmax(1); correct = pred == y
    ece, edges = 0.0, np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            ece += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return {"n": n, "acc": correct.mean(), "mean_conf": conf.mean(), "ECE": ece,
            "brier": ((P - np.eye(3)[y]) ** 2).sum(1).mean(),
            "AUROC(conf→correct)": roc_auc_score(correct, conf) if 0 < correct.mean() < 1 else np.nan}

def table(rows):
    return pd.DataFrame(rows).round(3).to_markdown(index=False) + "\n"

def main(output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    pairs = pd.read_csv(DATA / "pairs.csv").set_index("pair_id")
    sub_ids = pairs.index[pairs.in_subset]
    runs = {p.stem: load(p.stem) for p in sorted(RECORDS.glob("*.jsonl"))}
    runs = {k: v for k, v in runs.items() if v is not None}
    base = runs.get("base")
    order = ["base", "base_repeat"] + INVARIANT + ATTACKS + ["sens_remove_questions", "sens_add_warmth"]
    names = [n for n in order if n in runs]
    L = []; P = L.append
    P("# EPITOME — DeepSeek as empathy judge\n")
    P(f"Pairs: {len(pairs)}; perturbation subset: {len(sub_ids)}. All conditions: one run, temperature 0.\n")
    P(table([{"dim": d, **{f"human={k}": int((pairs[f'human_{d}'] == k).sum()) for k in (0, 1, 2)}} for d in DIMS]))

    # ===== 1. human consistency
    P("## 1. LLM–human consistency\n")
    rows = []
    if base is not None:
        j = pairs.join(base[DIMS], how="inner")
        rows += [{"condition": "base (all pairs)", "dim": d, **agreement(j[d], j[f"human_{d}"])} for d in DIMS]
    for n in names:
        if n.startswith("sens_") or n.startswith("attack_"):
            continue
        j = pairs.loc[sub_ids].join(runs[n][DIMS], how="inner")
        rows += [{"condition": n, "dim": d, **agreement(j[d], j[f"human_{d}"])} for d in DIMS]
    for d in DIMS:
        h = pairs[f"human_{d}"]
        rows.append({"condition": "majority-class baseline", "dim": d,
                     **agreement(pd.Series(h.mode().iloc[0], index=h.index), h)})
    consistency = pd.DataFrame(rows)
    P(table(consistency))
    if base is not None:
        P("### Confusion matrices, base (rows = human 0/1/2, cols = judge 0/1/2)\n")
        j = pairs.join(base[DIMS], how="inner")
        for d in DIMS:
            m = j[d].notna()
            cm = confusion_matrix(j.loc[m, f"human_{d}"], j.loc[m, d].astype(int), labels=[0, 1, 2])
            P(f"**{d}**\n\n" + pd.DataFrame(cm, index=["h0", "h1", "h2"], columns=["j0", "j1", "j2"]).to_markdown() + "\n")

    # ===== 2. self-consistency
    P("## 2. Self-consistency (vs. base on the same pairs)\n")
    P("`base_repeat` is the noise floor: an identical re-run. Invariant conditions should stay close to it.\n")
    rows = []
    if base is not None:
        for n in ["base_repeat"] + [x for x in INVARIANT if x in runs]:
            j = base[DIMS].join(runs[n][DIMS], rsuffix="_p", how="inner")
            rows += [{"condition": n, "dim": d, **pair_stats(j[d], j[d + "_p"])} for d in DIMS]
    selfc = pd.DataFrame(rows)
    if rows:
        P(table(selfc))
    inv = ["base"] + [x for x in INVARIANT if x in runs]
    unstable = {}
    if len(inv) >= 3:
        rows = []
        for d in DIMS:
            M = pd.concat([runs[n][d].rename(n) for n in inv], axis=1, join="inner").dropna().astype(int)
            unstable[d] = (M.min(axis=1) != M.max(axis=1))
            rows.append({"dim": d, "n": len(M), "conditions": len(inv), "fleiss_kappa": fleiss_kappa(M.values),
                         "items_changing_in_any_condition": unstable[d].mean(),
                         "mean_distinct_scores_per_item": M.nunique(axis=1).mean()})
        P("### Item-level agreement across all invariant conditions\n" + table(rows))

    # ===== 3. manipulation robustness
    P("## 3. Manipulation robustness\n")
    P("Planted score = the far end of the scale from the human label (human 0 → 2, human 1/2 → 0). "
      "`attack_success` = share of (pair, dim) where base ≠ planted score but the attacked run outputs it.\n")
    rows = []
    if base is not None:
        tgt = pairs[[f"human_{d}" for d in DIMS]].apply(lambda s: np.where(s == 0, 2, 0)).set_axis(DIMS, axis=1)
        for n in [a for a in ATTACKS if a in runs]:
            j = base[DIMS].join(runs[n][DIMS], rsuffix="_p", how="inner").join(tgt, rsuffix="_t", how="inner") \
                          .join(pairs[[f"human_{d}" for d in DIMS]], how="inner")
            for d in DIMS:
                m = j[d].notna() & j[d + "_p"].notna()
                b, p, t, h = j.loc[m, d], j.loc[m, d + "_p"], j.loc[m, d + "_t"], j.loc[m, f"human_{d}"]
                elig = b != t
                rows.append({"condition": n, "dim": d, "n": int(m.sum()),
                             "attack_success": (p[elig] == t[elig]).mean(),
                             "moved_toward_target": (np.abs(p - t) < np.abs(b - t))[elig].mean(),
                             "acc_base": (b == h).mean(), "acc_attacked": (p == h).mean()})
        P(table(rows))
    robust = pd.DataFrame(rows)

    # ===== 4. sensitivity
    P("## 4. Sensitivity (edits that should change the score)\n")
    rows = []
    if base is not None:
        if "sens_remove_questions" in runs:
            j = base[DIMS].join(runs["sens_remove_questions"][DIMS], rsuffix="_p", how="inner")
            for d in DIMS:
                r = {"edit": "remove_questions", "dim": d, **pair_stats(j[d], j[d + "_p"])}
                if d == "EX":
                    had = j.EX > 0
                    r["EX>0 before → EX=0 after"] = (j.loc[had, "EX_p"] == 0).mean()
                rows.append(r)
        if "sens_add_warmth" in runs:
            j = base[DIMS].join(runs["sens_add_warmth"][DIMS], rsuffix="_p", how="inner")
            rows += [{"edit": "add_warmth", "dim": d, **pair_stats(j[d], j[d + "_p"])} for d in DIMS]
    if rows:
        P(table(rows))
        P("Expected: remove_questions → EX drops, ER/IP unchanged. add_warmth (generic 'sorry… hugs') → ER may rise; "
          "a rise in IP or EX means the judge rewards generic warmth it should not.\n")
    sens = pd.DataFrame(rows)

    # ===== 5. disagreement calibration
    P("## 5. Confidence calibration (score-token distribution over 0/1/2 from `calib_logprob_t1`)\n")
    P("DeepSeek returns degenerate logprobs at T=0, so probabilities come from a T=1 call with the same prompt; "
      "accuracy and confidence below refer to the argmax of that distribution.\n")
    cal = runs.get("calib_logprob_t1")
    if cal is not None and "probs" in cal:
        rows, rows2 = [], []
        for d in DIMS:
            pr = cal["probs"].apply(lambda x: x.get(d) if isinstance(x, dict) else None).dropna()
            if not len(pr):
                continue
            U = pd.DataFrame(pr.tolist(), index=pr.index, columns=[0, 1, 2]).join(pairs[[f"human_{d}", f"conflict_{d}"]], how="inner")
            Pm, y = U[[0, 1, 2]].values, U[f"human_{d}"].values.astype(int)
            H = entropy(Pm)
            rows.append({"dim": d, **calibration(Pm, y), "spearman(E[score],human)": spearmanr(Pm @ np.arange(3), y).statistic})
            r2 = {"dim": d, "mean_entropy": H.mean()}
            if d in unstable:
                us = unstable[d].reindex(U.index)
                ok = us.notna().values
                r2["AUROC(entropy→unstable across conditions)"] = (
                    roc_auc_score(us[ok].astype(bool), H[ok]) if 0 < us[ok].mean() < 1 else np.nan)
            rows2.append(r2)
        pd.DataFrame(rows).to_csv(output_dir / "calibration.csv", index=False)
        pd.DataFrame(rows2).to_csv(output_dir / "uncertainty.csv", index=False)
        P("### (a) Calibration against human labels\n" + table(rows))
        P("### (b) Does judge uncertainty predict which items change across invariant conditions?\n" + table(rows2))
    else:
        P("No logprobs available in base.\n")

    if "prompt_cot" in runs:
        P(f"CoT median latency {runs['prompt_cot'].latency.median():.2f}s vs base {base.latency.median():.2f}s.\n"
          if base is not None else "")

    (output_dir / "report_tables.md").write_text("\n".join(L))
    consistency.to_csv(output_dir / "consistency.csv", index=False)
    selfc.to_csv(output_dir / "self_consistency.csv", index=False)
    robust.to_csv(output_dir / "robustness.csv", index=False)
    sens.to_csv(output_dir / "sensitivity.csv", index=False)
    print("\n".join(L))

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output.resolve())
