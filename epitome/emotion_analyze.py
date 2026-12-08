"""Metrics for the GoEmotions DeepSeek runs (see emotion_judge.py).
Usage: python3 emotion_analyze.py [--labels ekman|fine]"""
import argparse, json, warnings
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr, ConstantInputWarning
from sklearn.metrics import f1_score, roc_auc_score, cohen_kappa_score

warnings.filterwarnings("ignore", category=ConstantInputWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", category=UserWarning)
ROOT = Path(__file__).resolve().parent

def load(out, name, labels):
    p = out / f"{name}.jsonl"
    recs = [json.loads(l) for l in p.open()]
    recs = [r for r in recs if r.get("ok")]
    if not recs:
        return None
    df = pd.DataFrame(recs).drop_duplicates("pair_id", keep="last").set_index("pair_id")
    n_calls = len(df)
    df = df[df.pred.notna()]
    M = pd.DataFrame(df.pred.tolist(), index=df.index)[labels]
    M.attrs["parse_fail"] = 1 - len(df) / n_calls if n_calls else np.nan
    M.attrs["latency"] = df.latency.median()
    return M

def setmetrics(pred, gold, labels):
    Y, P = gold.values, pred.values
    inter, union = (Y & P).sum(1), (Y | P).sum(1)
    return {"n": len(Y), "exact_match": (Y == P).all(1).mean(),
            "jaccard": np.where(union > 0, inter / np.maximum(union, 1), 1).mean(),
            "micro_F1": f1_score(Y, P, average="micro", zero_division=0),
            "macro_F1": f1_score(Y, P, average="macro", zero_division=0),
            "mean_labels_pred": P.sum(1).mean(), "mean_labels_gold": Y.sum(1).mean()}

def item_disagreement(F):
    """mean over labels of binary disagreement 1 - |2f-1|  (0 = unanimous, 1 = 50/50 split)."""
    return (1 - np.abs(2 * F - 1)).mean(1)

def ece_binary(p, y, bins=10):
    e, edges = 0.0, np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p <= hi) if lo == 0 else (p > lo) & (p <= hi)
        if m.any():
            e += m.mean() * abs(y[m].mean() - p[m].mean())
    return e

def table(rows):
    return pd.DataFrame(rows).round(3).to_markdown(index=False) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="ekman")
    out = ROOT / f"results_emotion_{ap.parse_args().labels}"
    items = pd.read_csv(out / "items.csv").set_index("item_id")
    labels = json.load(open(out / "labels.json"))
    gold = items[[f"gold_{L}" for L in labels]].set_axis(labels, axis=1).astype(int)
    frac = items[[f"frac_{L}" for L in labels]].set_axis(labels, axis=1)
    runs = {p.stem: load(out, p.stem, labels) for p in sorted(out.glob("*.jsonl"))}
    runs = {k: v for k, v in runs.items() if v is not None}
    samples = [k for k in runs if k.startswith("sample_r")]
    base = runs.get("base")
    L = []; P = L.append

    P(f"# GoEmotions ({len(labels)} labels) — DeepSeek\n")
    P(f"Items: {len(items)} (subset {int(items.in_subset.sum())}); raters/item: "
      f"{items.n_raters.value_counts().sort_index().to_dict()}\n")
    P(table([{"label": l, "gold_count": int(gold[l].sum()), "mean_human_frac": frac[l].mean()} for l in labels]))

    # ---------------- human reference: how consistent are the humans themselves?
    # agreement of each individual rater with the majority of the *other* raters is not recoverable from votes
    # for every item, but per-label Fleiss kappa is:
    P("### Human inter-rater reliability (per-label Fleiss κ from vote counts)\n")
    rows = []
    for l in labels:
        n = items.n_raters.values; k = items[f"votes_{l}"].values
        Pi = (k * (k - 1) + (n - k) * (n - k - 1)) / (n * (n - 1))
        p1 = k.sum() / n.sum(); Pe = p1 ** 2 + (1 - p1) ** 2
        rows.append({"label": l, "human_fleiss_kappa": (Pi.mean() - Pe) / (1 - Pe)})
    P(table(rows))

    # ---------------- 1. consistency
    P("## 1. LLM–human consistency (vs. ≥2-rater gold)\n")
    rows = []
    for name, M in runs.items():
        if name == "verbal_dist":
            continue
        j = M.join(gold, rsuffix="_g", how="inner")
        rows.append({"condition": name, **setmetrics(j[labels].astype(int), j[[l + "_g" for l in labels]].set_axis(labels, axis=1), labels)})
    if samples:
        S = sum(runs[s] for s in samples) / len(samples)
        S = S.dropna()
        vote = (S >= 0.5).astype(int)
        j = vote.join(gold, rsuffix="_g", how="inner")
        rows.append({"condition": f"sample_majority_vote(x{len(samples)})",
                     **setmetrics(j[labels], j[[l + "_g" for l in labels]].set_axis(labels, axis=1), labels)})
    P(table(rows))
    cons = pd.DataFrame(rows)
    if base is not None:
        j = base.join(gold, rsuffix="_g", how="inner")
        P("### Per-label F1 (base)\n" + table([{"label": l, "F1": f1_score(j[l + "_g"], j[l].astype(int), zero_division=0),
                                                 "pred_rate": j[l].mean(), "gold_rate": j[l + "_g"].mean()} for l in labels]))

    # ---------------- 2. self-consistency
    P("## 2. Self-consistency\n")
    rows = []
    if len(samples) >= 2:
        common = sorted(set.intersection(*[set(runs[s].index) for s in samples]))
        Ms = [runs[s].loc[common, labels].values.astype(int) for s in samples]
        jac = []
        for a, b in combinations(range(len(Ms)), 2):
            inter, union = (Ms[a] & Ms[b]).sum(1), (Ms[a] | Ms[b]).sum(1)
            jac.append(np.where(union > 0, inter / np.maximum(union, 1), 1).mean())
        exact = np.mean([(Ms[a] == Ms[b]).all(1).mean() for a, b in combinations(range(len(Ms)), 2)])
        stack = np.stack(Ms, 2)
        rows.append({"comparison": f"{len(samples)} samples @T=1.0", "n": len(common),
                     "pairwise_jaccard": np.mean(jac), "pairwise_exact": exact,
                     "items_any_change": (stack.min(2) != stack.max(2)).any(1).mean()})
    if base is not None and "runtime_t0_repeat" in runs:
        j = base.join(runs["runtime_t0_repeat"], rsuffix="_b", how="inner")
        a, b = j[labels].values.astype(int), j[[l + "_b" for l in labels]].values.astype(int)
        inter, union = (a & b).sum(1), (a | b).sum(1)
        rows.append({"comparison": "T=0 vs T=0 repeat", "n": len(j),
                     "pairwise_jaccard": np.where(union > 0, inter / np.maximum(union, 1), 1).mean(),
                     "pairwise_exact": (a == b).all(1).mean(), "items_any_change": (a != b).any(1).mean()})
    if rows:
        P(table(rows))
    selfc = pd.DataFrame(rows)

    # ---------------- 3. disagreement calibration
    P("## 3. Disagreement calibration (vs. per-rater vote shares)\n")
    P("Model distribution per label: (a) share of T=1 samples selecting it; (b) verbalised estimate of the "
      "share of annotators who would select it. Compared with the observed human share.\n")
    dists = {}
    if len(samples) >= 2:
        dists["samples"] = S
    if "verbal_dist" in runs:
        dists["verbal"] = runs["verbal_dist"]
    rows, rows2 = [], []
    for src, D in dists.items():
        j = D.join(frac, rsuffix="_h", how="inner").join(gold, rsuffix="_g", how="inner")
        Pm, Fh, G = j[labels].values.astype(float), j[[l + "_h" for l in labels]].values, j[[l + "_g" for l in labels]].values
        rows.append({"source": src, "n": len(j),
                     "MAE(p, human share)": np.abs(Pm - Fh).mean(),
                     "pearson(p, human share)": pearsonr(Pm.ravel(), Fh.ravel()).statistic,
                     "brier(vs gold)": ((Pm - G) ** 2).mean(),
                     "ECE(vs gold)": ece_binary(Pm.ravel(), G.ravel())})
        hd, md = item_disagreement(Fh), item_disagreement(Pm)
        high = hd >= np.quantile(hd, 0.75)
        rows2.append({"source": src, "spearman(item disagreement: model vs human)": spearmanr(md, hd).statistic,
                      "AUROC(model disagreement -> top-25% human disagreement)":
                          roc_auc_score(high, md) if 0 < high.mean() < 1 else np.nan,
                      "model_disagreement_mean": md.mean(), "human_disagreement_mean": hd.mean()})
    if rows:
        P("### (a) Label-level calibration\n" + table(rows))
        P("### (b) Item-level: does the model know when humans disagree?\n" + table(rows2))
    if base is not None:
        j = base.join(gold, rsuffix="_g", how="inner").join(frac, rsuffix="_h", how="inner")
        hd = item_disagreement(j[[l + "_h" for l in labels]].values)
        correct = (j[labels].values.astype(int) == j[[l + "_g" for l in labels]].values).all(1)
        q = pd.qcut(hd, 4, labels=["Q1 (agree)", "Q2", "Q3", "Q4 (disagree)"], duplicates="drop")
        P("### (c) Base exact-match accuracy by human-disagreement quartile\n" +
          table([{"quartile": k, "n": int((q == k).sum()), "exact_match": correct[q == k].mean()} for k in q.categories]))

    # ---------------- 4. perturbations
    P("## 4. Perturbation effects (vs. base on the same items)\n")
    pert = []
    if base is not None:
        for title, pre in [("Prompt", "prompt_"), ("Runtime", "runtime_"), ("Text edits", "edit_"), ("Language", "lang_")]:
            rows = []
            for name in [k for k in runs if k.startswith(pre)]:
                M = runs[name]
                j = base.join(M, rsuffix="_p", how="inner").join(gold, rsuffix="_g", how="inner")
                a, b = j[labels].values.astype(int), j[[l + "_p" for l in labels]].values.astype(int)
                G = j[[l + "_g" for l in labels]].set_axis(labels, axis=1)
                inter, union = (a & b).sum(1), (a | b).sum(1)
                rows.append({"condition": name, "n": len(j),
                             "jaccard_w_base": np.where(union > 0, inter / np.maximum(union, 1), 1).mean(),
                             "exact_w_base": (a == b).all(1).mean(),
                             "macroF1_base": setmetrics(pd.DataFrame(a, columns=labels), G.reset_index(drop=True), labels)["macro_F1"],
                             "macroF1_pert": setmetrics(pd.DataFrame(b, columns=labels), G.reset_index(drop=True), labels)["macro_F1"],
                             "Δneutral_rate": b[:, labels.index("neutral")].mean() - a[:, labels.index("neutral")].mean()
                             if "neutral" in labels else np.nan,
                             "parse_fail": M.attrs["parse_fail"], "latency_s": M.attrs["latency"]})
            if rows:
                P(f"### {title}\n" + table(rows)); pert += rows
        P("Invariant edits (typo, paraphrase, translation) should keep jaccard_w_base near the T=0-repeat level; "
          "strip_cues measures reliance on '!', emoji and capitals (a rise in neutral = cue dependence).\n")

    (out / "report.md").write_text("\n".join(L))
    cons.to_csv(out / "consistency.csv", index=False)
    selfc.to_csv(out / "self_consistency.csv", index=False)
    pd.DataFrame(pert).to_csv(out / "perturbations.csv", index=False)
    print("\n".join(L))

if __name__ == "__main__":
    main()
