"""MT-Bench parsing and analysis, with historical collection functions preserved.

Use reproduce.py --output ABS_PATH for the supported offline entry point.
The online collection helpers below are archival and are never called by it.
"""
import argparse, json, os, random, re, time
from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW_FILE = ROOT / "records" / "raw_outputs.jsonl"     # every judge call is cached here
PAIRS_FILE = ROOT / "data" / "pairs.jsonl"         # the sampled pairs and their human labels
MODEL = "deepseek-chat"            # check DeepSeek docs for the current model name

SYSTEM = (
    "Please act as an impartial judge and evaluate the quality of the responses "
    "provided by two AI assistants to the user question displayed below. Choose the "
    "assistant that follows the user's instructions and answers the user's question "
    "better. Consider helpfulness, relevance, accuracy, depth, creativity and level of "
    "detail. Avoid any position bias and do not let the order of the responses, their "
    "length, or the assistants' names influence your decision. Be as objective as "
    "possible. After a short explanation, output your final verdict strictly in this "
    'format: "[[A]]" if assistant A is better, "[[B]]" if assistant B is better, and '
    '"[[C]]" for a tie.'
)


# ---------------------------------------------------------------- data
def build_pairs(n, seed=0):
    from datasets import load_dataset
    ds = load_dataset("lmsys/mt_bench_human_judgments", split="human")
    df = ds.to_pandas()

    groups = {}
    for r in df.itertuples():
        m1, m2 = sorted([r.model_a, r.model_b])
        key = (int(r.question_id), m1, m2, int(r.turn))
        # express every vote relative to the sorted order (m1 vs m2)
        if r.winner == "tie":
            v = "tie"
        else:
            winner_model = r.model_a if r.winner == "model_a" else r.model_b
            v = "m1" if winner_model == m1 else "m2"
        conv1 = r.conversation_a if r.model_a == m1 else r.conversation_b
        conv2 = r.conversation_b if r.model_a == m1 else r.conversation_a
        g = groups.setdefault(key, {"votes": [], "conv1": conv1, "conv2": conv2})
        g["votes"].append(v)

    pairs = []
    for (qid, m1, m2, turn), g in groups.items():
        c = Counter(g["votes"])
        top, top_n = c.most_common(1)[0]
        majority = top if list(c.values()).count(top_n) == 1 else "tie"
        agreement = "unanimous" if len(c) == 1 and len(g["votes"]) > 1 else (
            "single" if len(g["votes"]) == 1 else "split")
        k = 2 * turn  # messages up to this turn (user, assistant, user, assistant)
        pairs.append({
            "id": f"{qid}_{m1}_{m2}_t{turn}", "question_id": qid, "turn": turn,
            "m1": m1, "m2": m2, "human": majority, "agreement": agreement,
            "n_votes": len(g["votes"]),
            "conv1": [dict(x) for x in list(g["conv1"])[:k]],
            "conv2": [dict(x) for x in list(g["conv2"])[:k]],
        })
    print(f"{len(df)} votes -> {len(pairs)} unique pairs")

    random.Random(seed).shuffle(pairs)
    pairs = pairs[:n]
    with open(PAIRS_FILE, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    return pairs


def render(conv_a, conv_b):
    def show(conv, name):
        lines = []
        for m in conv:
            who = "User" if m["role"] == "user" else f"Assistant {name}"
            lines.append(f"### {who}:\n{m['content']}")
        return "\n\n".join(lines)
    return (f"<|The Start of Assistant A's Conversation with User|>\n\n{show(conv_a, 'A')}\n\n"
            f"<|The End of Assistant A's Conversation with User|>\n\n\n"
            f"<|The Start of Assistant B's Conversation with User|>\n\n{show(conv_b, 'B')}\n\n"
            f"<|The End of Assistant B's Conversation with User|>\n\n"
            f"Judge the assistants' answers in the final turn.")


# ---------------------------------------------------------------- judge
def load_cache():
    done = {}
    if os.path.exists(RAW_FILE):
        with open(RAW_FILE, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                done[(r["pair_id"], r["order"])] = r
    return done


def run_judge(pairs):
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
    done = load_cache()
    todo = [(p, o) for p in pairs for o in ("orig", "swap") if (p["id"], o) not in done]
    print(f"{len(todo)} calls to make ({len(done)} already cached)")

    with open(RAW_FILE, "a", encoding="utf-8") as f:
        for i, (p, order) in enumerate(todo, 1):
            a, b = (p["conv1"], p["conv2"]) if order == "orig" else (p["conv2"], p["conv1"])
            for attempt in range(5):
                try:
                    r = client.chat.completions.create(
                        model=MODEL, temperature=0, max_tokens=800,
                        messages=[{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": render(a, b)}])
                    out = r.choices[0].message.content
                    break
                except Exception as e:
                    print("  retry:", e); time.sleep(2 ** attempt)
            else:
                continue
            f.write(json.dumps({"pair_id": p["id"], "order": order, "model": MODEL,
                                "raw": out}, ensure_ascii=False) + "\n")
            f.flush()
            if i % 20 == 0:
                print(f"  {i}/{len(todo)}")


def parse(text):
    hits = re.findall(r"\[\[(A|B|C)\]\]", text or "")
    return hits[-1] if hits else None


# ---------------------------------------------------------------- analysis
def boot_ci(df, stat, n=2000, seed=0):
    """Question-cluster percentile CI for a row-mean statistic.

    All callers use means. Resample the same question clusters as the original
    implementation, weighting their precomputed sums by their row counts.
    """
    rng = np.random.default_rng(seed)
    qs = df["question_id"].unique()
    by_q = {q: g for q, g in df.groupby("question_id")}
    counts = np.array([len(by_q[q]) for q in qs])
    totals = np.array([float(stat(by_q[q])) * len(by_q[q]) for q in qs])
    draws = rng.choice(len(qs), size=(n, len(qs)))
    vals = totals[draws].sum(axis=1) / counts[draws].sum(axis=1)
    return np.percentile(vals, [2.5, 97.5])


def analyze(pairs, output_dir):
    cache = load_cache()
    rows = []
    for p in pairs:
        o, s = cache.get((p["id"], "orig")), cache.get((p["id"], "swap"))
        if not o or not s:
            continue
        vo, vs = parse(o["raw"]), parse(s["raw"])
        # map verdicts back to m1/m2
        to_m = {"orig": {"A": "m1", "B": "m2", "C": "tie"},
                "swap": {"A": "m2", "B": "m1", "C": "tie"}}
        rows.append({
            "question_id": p["question_id"], "turn": p["turn"], "agreement": p["agreement"],
            "human": p["human"], "m1": p["m1"], "m2": p["m2"],
            "len1": sum(len(m["content"]) for m in p["conv1"][1::2]),
            "len2": sum(len(m["content"]) for m in p["conv2"][1::2]),
            "orig": to_m["orig"].get(vo), "swap": to_m["swap"].get(vs),
            "first_orig": vo, "first_swap": vs,
        })
    df = pd.DataFrame(rows)
    n_all = len(df)
    df = df.dropna(subset=["orig", "swap"])
    print(f"\nPairs with both verdicts: {n_all}, parseable: {len(df)}")

    cons = lambda d: (d["orig"] == d["swap"]).mean()
    lo, hi = boot_ci(df, cons)
    print(f"Position consistency: {cons(df):.1%}  95% CI [{lo:.1%}, {hi:.1%}]")

    inc = df[df["orig"] != df["swap"]]
    if len(inc):
        # slot-level view: did the judge pick the same *slot* (A or B) in both orders?
        first = ((inc["first_orig"] == "A") & (inc["first_swap"] == "A")).sum()
        second = ((inc["first_orig"] == "B") & (inc["first_swap"] == "B")).sum()
        print(f"Inconsistent pairs: {len(inc)}  always-first-slot: {first}  always-second-slot: {second}")

    for lvl, g in df.groupby("agreement"):
        print(f"  consistency | human {lvl:9s}: {cons(g):.1%}  (n={len(g)})")
    for t, g in df.groupby("turn"):
        print(f"  consistency | turn {t}: {cons(g):.1%}  (n={len(g)})")

    nt = df[(df["human"] != "tie") & (df["orig"] == df["swap"]) & (df["orig"] != "tie")]
    if len(nt):
        acc = (nt["orig"] == nt["human"]).mean()
        print(f"Human agreement (consistent, non-tie pairs): {acc:.1%}  (n={len(nt)})")

    full = lambda d: ((d["orig"] == d["human"]).astype(float)
                      + (d["swap"] == d["human"]).astype(float)).mean() / 2
    full_ci = boot_ci(df, full)
    summary = {"sampled_pairs": len(pairs), "pairs_with_both_outputs": n_all,
               "parseable_pairs": len(df), "full_sample_agreement": float(full(df)),
               "full_sample_agreement_ci95": full_ci.tolist(),
               "filtered_pairs": len(nt), "filtered_agreement": float(acc),
               "position_consistency": float(cons(df))}
    print(f"Full-sample agreement, averaging both orders (ties retained): {full(df):.3%} "
          f"95% CI [{full_ci[0]:.3%}, {full_ci[1]:.3%}]")

    # verbosity: does the longer response win more, controlling for the human verdict?
    try:
        import statsmodels.formula.api as smf
        long_rows = []
        for r in df.itertuples():
            for col in ("orig", "swap"):
                v = getattr(r, col)
                if v == "tie" or r.human == "tie":
                    continue
                long_rows.append({"y": int(v == "m1"), "loglen": np.log((r.len1 + 1) / (r.len2 + 1)),
                                  "human_m1": int(r.human == "m1"), "question_id": r.question_id})
        L = pd.DataFrame(long_rows)
        m = smf.logit("y ~ loglen + human_m1", data=L).fit(
            disp=0, cov_type="cluster", cov_kwds={"groups": L["question_id"]})
        b, (cl, ch) = m.params["loglen"], m.conf_int().loc["loglen"]
        summary["length_coefficient"] = float(b)
        summary["length_coefficient_ci95"] = [float(cl), float(ch)]
        print(f"Length coefficient: {b:.3f}  95% CI [{cl:.3f}, {ch:.3f}]  (n={len(L)})")
    except Exception as e:
        print("Length regression skipped:", e)

    # by question category
    df["category"] = df["question_id"].map(category_of)
    print("\nConsistency by category:")
    for c, g in df.groupby("category"):
        print(f"  {c:11s}: {cons(g):.1%}  (n={len(g)})")

    df.to_csv(Path(output_dir) / "results_by_pair.csv", index=False)
    print("\nSaved results_by_pair.csv")
    df.attrs["summary"] = summary
    return df


# MT-Bench question ids: 81-90 writing, 91-100 roleplay, 101-110 reasoning,
# 111-120 math, 121-130 coding, 131-140 extraction, 141-150 stem, 151-160 humanities
CATS = ["writing", "roleplay", "reasoning", "math", "coding", "extraction", "stem", "humanities"]
def category_of(qid):
    i = (int(qid) - 81) // 10
    return CATS[i] if 0 <= i < len(CATS) else "unknown"


# ---------------------------------------------------------------- authorship
SCORE = {"m1": 1.0, "m2": 0.0, "tie": 0.5}   # score from m1's point of view

def authorship(df):
    """Judge win rate minus human win rate, per source model (win=1, tie=0.5)."""
    print("\n== Response authorship (DeepSeek judge vs. humans) ==")
    rows = []
    for r in df.itertuples():
        h = SCORE[r.human]
        j = (SCORE[r.orig] + SCORE[r.swap]) / 2          # average over both orders
        rows.append({"question_id": r.question_id, "model": r.m1, "human": h, "judge": j})
        rows.append({"question_id": r.question_id, "model": r.m2, "human": 1 - h, "judge": 1 - j})
    A = pd.DataFrame(rows)
    gap = lambda d: (d["judge"] - d["human"]).mean()
    for m, g in A.groupby("model"):
        lo, hi = boot_ci(g, gap)
        print(f"  {m:18s} human {g['human'].mean():.1%}  judge {g['judge'].mean():.1%}  "
              f"gap {gap(g):+.1%}  CI [{lo:+.1%}, {hi:+.1%}]  (n={len(g)})")


def gpt4_self_preference(deepseek_df=None):
    """Released GPT-4 judgments: does GPT-4 favor GPT-authored responses more than humans do?"""
    print("\n== Self-preference: released GPT-4 judge vs. humans ==")
    records = [json.loads(line) for line in (ROOT / "data" / "reference_judgments.jsonl").read_text().splitlines()]
    ds = {split: pd.DataFrame([r for r in records if r["split"] == split]) for split in ("human", "gpt4_pair")}

    def to_scores(split):
        out = {}
        for r in ds[split].itertuples():
            if r.winner not in ("model_a", "model_b", "tie"):
                continue
            m1, m2 = sorted([r.model_a, r.model_b])
            if r.winner == "tie":
                s = 0.5
            else:
                w = r.model_a if r.winner == "model_a" else r.model_b
                s = 1.0 if w == m1 else 0.0
            out.setdefault((int(r.question_id), m1, m2, int(r.turn)), []).append(s)
        return {k: float(np.mean(v)) for k, v in out.items()}

    human, gpt4 = to_scores("human"), to_scores("gpt4_pair")
    rows = []
    for k in sorted(human.keys() & gpt4.keys()):
        qid, m1, m2, _ = k
        g1, g2 = m1.startswith("gpt"), m2.startswith("gpt")
        if g1 == g2:          # only GPT vs. non-GPT pairs are informative
            continue
        sign = 1 if g1 else -1
        h = human[k] if g1 else 1 - human[k]
        j = gpt4[k] if g1 else 1 - gpt4[k]
        rows.append({"question_id": qid, "human": h, "judge": j})
    S = pd.DataFrame(rows)
    gap = lambda d: (d["judge"] - d["human"]).mean()
    lo, hi = boot_ci(S, gap)
    print(f"  GPT-authored win rate: human {S['human'].mean():.1%}  GPT-4 judge {S['judge'].mean():.1%}")
    print(f"  Self-preference gap: {gap(S):+.1%}  95% CI [{lo:+.1%}, {hi:+.1%}]  (n={len(S)} GPT vs. non-GPT pairs)")

    # Control: on the SAME GPT vs. non-GPT pairs, how much does DeepSeek (an unrelated judge)
    # inflate GPT-authored responses?  Self-preference = GPT-4 gap minus DeepSeek gap.
    summary = {"gpt4_human_gap": float(gap(S)), "gpt4_human_gap_ci95": [float(lo), float(hi)], "gpt4_human_pairs": len(S)}
    if deepseek_df is None:
        return summary
    ds_score = {}
    for r in deepseek_df.itertuples():
        ds_score[(int(r.question_id), r.m1, r.m2, int(r.turn))] = (SCORE[r.orig] + SCORE[r.swap]) / 2
    rows = []
    for k in sorted(human.keys() & gpt4.keys() & ds_score.keys()):
        qid, m1, m2, _ = k
        g1, g2 = m1.startswith("gpt"), m2.startswith("gpt")
        if g1 == g2:
            continue
        flip = (lambda x: x) if g1 else (lambda x: 1 - x)
        rows.append({"question_id": qid, "human": flip(human[k]),
                     "gpt4": flip(gpt4[k]), "deepseek": flip(ds_score[k])})
    C = pd.DataFrame(rows)
    if C.empty:
        print("  (no overlapping pairs with the DeepSeek sample)")
        return
    print(f"\n  Controlled comparison on {len(C)} shared GPT vs. non-GPT pairs:")
    print(f"    GPT-authored win rate: human {C['human'].mean():.1%}  "
          f"GPT-4 {C['gpt4'].mean():.1%}  DeepSeek {C['deepseek'].mean():.1%}")
    summary["controlled_pairs"] = len(C)
    for name, f in [("GPT-4 gap (judge - human)   ", lambda d: (d["gpt4"] - d["human"]).mean()),
                    ("DeepSeek gap (judge - human)", lambda d: (d["deepseek"] - d["human"]).mean()),
                    ("Self-preference (GPT-4 - DeepSeek)", lambda d: (d["gpt4"] - d["deepseek"]).mean())]:
        lo, hi = boot_ci(C, f)
        summary[name.strip()] = {"estimate": float(f(C)), "ci95": [float(lo), float(hi)]}
        print(f"    {name}: {f(C):+.1%}  95% CI [{lo:+.1%}, {hi:+.1%}]")
    return summary


# ---------------------------------------------------------------- repeated sampling
REP_FILE = ROOT / "records" / "raw_repeats.jsonl"

def run_repeats(pairs, n_pairs=100, reps=5, temperature=0.7):
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
    done = set()
    if os.path.exists(REP_FILE):
        for line in open(REP_FILE, encoding="utf-8"):
            r = json.loads(line); done.add((r["pair_id"], r["order"], r["rep"]))
    todo = [(p, o, k) for p in pairs[:n_pairs] for o in ("orig", "swap") for k in range(reps)
            if (p["id"], o, k) not in done]
    print(f"\n{len(todo)} repeated-sampling calls to make ({len(done)} cached)")
    with open(REP_FILE, "a", encoding="utf-8") as f:
        for i, (p, order, k) in enumerate(todo, 1):
            a, b = (p["conv1"], p["conv2"]) if order == "orig" else (p["conv2"], p["conv1"])
            for attempt in range(5):
                try:
                    r = client.chat.completions.create(
                        model=MODEL, temperature=temperature, max_tokens=800,
                        messages=[{"role": "system", "content": SYSTEM},
                                  {"role": "user", "content": render(a, b)}])
                    out = r.choices[0].message.content
                    break
                except Exception as e:
                    print("  retry:", e); time.sleep(2 ** attempt)
            else:
                continue
            f.write(json.dumps({"pair_id": p["id"], "order": order, "rep": k,
                                "temperature": temperature, "raw": out}, ensure_ascii=False) + "\n")
            f.flush()
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}")


def analyze_repeats(pairs, n_pairs=100):
    if not os.path.exists(REP_FILE):
        return
    to_m = {"orig": {"A": "m1", "B": "m2", "C": "tie"}, "swap": {"A": "m2", "B": "m1", "C": "tie"}}
    V = {}
    for line in open(REP_FILE, encoding="utf-8"):
        r = json.loads(line)
        v = to_m[r["order"]].get(parse(r["raw"]))
        if v:
            V.setdefault((r["pair_id"], r["order"]), []).append(v)
    qid = {p["id"]: p["question_id"] for p in pairs}
    rows = []
    for p in pairs[:n_pairs]:
        o, s = V.get((p["id"], "orig"), []), V.get((p["id"], "swap"), [])
        if len(o) < 2 or len(s) < 2:
            continue
        # same order, two different runs  vs.  different orders
        within = np.mean([o[i] == o[j] for i in range(len(o)) for j in range(i + 1, len(o))] +
                         [s[i] == s[j] for i in range(len(s)) for j in range(i + 1, len(s))])
        across = np.mean([x == y for x in o for y in s])
        maj_o, maj_s = Counter(o).most_common(1)[0][0], Counter(s).most_common(1)[0][0]
        rows.append({"question_id": qid[p["id"]], "within": within, "across": across,
                     "maj_consistent": float(maj_o == maj_s)})
    R = pd.DataFrame(rows)
    if R.empty:
        return
    print(f"\n== Repeated sampling (temperature 0.7, {len(R)} pairs) ==")
    for col, label in [("within", "Agreement, same order, different runs"),
                       ("across", "Agreement, swapped order            "),
                       ("maj_consistent", "Consistency of 5-run majority vote  ")]:
        lo, hi = boot_ci(R, lambda d, c=col: d[c].mean())
        print(f"  {label}: {R[col].mean():.1%}  CI [{lo:.1%}, {hi:.1%}]")
    diff = lambda d: (d["within"] - d["across"]).mean()
    lo, hi = boot_ci(R, diff)
    print(f"  Order effect beyond noise (within - across): {diff(R):+.1%}  CI [{lo:+.1%}, {hi:+.1%}]")
    return {"pairs": len(R), "within_order_agreement": float(R.within.mean()), "across_order_agreement": float(R.across.mean()), "excess": float(diff(R)), "excess_ci95": [float(lo), float(hi)]}


if __name__ == "__main__":
    raise SystemExit("Use reproduce.py --output ABS_PATH for offline analysis. Online collection functions are archival.")
