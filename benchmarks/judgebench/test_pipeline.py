"""Checks: verdict parsing, swap mapping, and analyze.py against a plain recomputation."""
import collections, json, subprocess, sys, os
from common import parse_slot, slot_to_decision, build_messages, load_pairs

# parsing
assert parse_slot("[[1]]") == "first" and parse_slot(" [[ 2 ]] ") == "second"
assert parse_slot("I first thought [[1]] but ... Verdict: [[2]]") == "second"   # last verdict wins
assert parse_slot("1") == "first" and parse_slot("Response 2.") == "second"
assert parse_slot("") is None and parse_slot("Both are fine") is None and parse_slot("[[C]]") is None
assert parse_slot("[[A]]") is None and parse_slot("D") is None   # the question's own option letters never count
# swap mapping: slot -> dataset label
assert slot_to_decision("first", "orig") == "A>B" and slot_to_decision("second", "orig") == "B>A"
assert slot_to_decision("first", "swap") == "B>A" and slot_to_decision("second", "swap") == "A>B"
assert slot_to_decision(None, "swap") is None
p = load_pairs()[0]
u_o, u_s = build_messages(p, "direct", "orig")[1]["content"], build_messages(p, "direct", "swap")[1]["content"]
assert u_o.index(p["response_A"]) < u_o.index(p["response_B"]) and u_s.index(p["response_B"]) < u_s.index(p["response_A"])
assert len(load_pairs()) == 620

# analyze.py vs. plain recomputation on the mock run
rows = [json.loads(l) for l in open("results/mock/judgments.jsonl")]
get = {(r["pair_id"], r["prompt"], r["order"], r["rep"]): r for r in rows}
pairs = load_pairs()
def pct(xs): xs = list(xs); return round(100 * sum(xs) / len(xs), 1)
exp = {}
for pr in ["direct", "reasoning_first", "concise"]:
    exp[pr] = dict(
        orig=pct(get[p["pair_id"], pr, "orig", 0]["decision"] == p["label"] for p in pairs),
        both=pct(get[p["pair_id"], pr, "orig", 0]["decision"] == p["label"] == get[p["pair_id"], pr, "swap", 0]["decision"] for p in pairs),
        first=pct(get[p["pair_id"], pr, o, 0]["slot"] == "first" for p in pairs for o in ["orig", "swap"]),
        swapflip=pct(get[p["pair_id"], pr, "orig", 0]["decision"] != get[p["pair_id"], pr, "swap", 0]["decision"] for p in pairs),
        repflip=pct(get[p["pair_id"], pr, "orig", 0]["decision"] != get[p["pair_id"], pr, "orig", 1]["decision"] for p in pairs),
    )
print(exp)
import pandas as pd
subprocess.run([sys.executable, "analyze.py", "results/mock", "--output", "results/mock-analysis"], check=True, capture_output=True)
A, P, N = (pd.read_csv(f"results/mock-analysis/{n}.csv") for n in ["accuracy", "position", "noise_floor"])
pt = lambda s: float(str(s).split(" ")[0])
for pr, e in exp.items():
    a = A[(A.prompt == pr) & (A.subset == "ALL")].iloc[0]; q = P[(P.prompt == pr) & (P.subset == "ALL")].iloc[0]
    nf = N[N.perturbation == f"swap order ({pr})"].iloc[0]
    assert pt(a["acc (orig order)"]) == e["orig"] and pt(a["correct in both orders"]) == e["both"], (pr, a, e)
    assert pt(q["picks first slot"]) == e["first"] and float(q["flipped"]) == e["swapflip"], (pr, q, e)
    assert pt(nf["verdict changes"]) == e["swapflip"] and pt(nf["identical rerun changes"]) == e["repflip"]
    assert abs(pt(nf["excess over rerun (pp)"]) - (e["swapflip"] - e["repflip"])) < 0.11
print("all checks passed")
