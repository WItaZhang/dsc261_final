"""Show why verdicts failed to parse.   python diagnose.py results/deepseek-flash"""
import collections
import json
import sys

from common import load_pairs

run = sys.argv[1]
src = {p["pair_id"]: p["source"] for p in load_pairs()}
rows = [json.loads(l) for l in open(f"{run}/judgments.jsonl")]
bad = [r for r in rows if r["slot"] is None]

print("== failures by prompt x source ==")
c = collections.Counter((r["prompt"], src[r["pair_id"]]) for r in bad)
for (p, s), n in sorted(c.items()):
    print(f"  {p:16s} {s:28s} {n}")

print("\n== short failed responses (direct / concise) ==")
c = collections.Counter((r["prompt"], r["response"][:40]) for r in bad if r["prompt"] != "reasoning_first")
for (p, t), n in c.most_common():
    print(f"  {p:10s} {t!r:30s} x{n}")

print("\n== failed reasoning_first calls ==")
for r in bad:
    if r["prompt"] == "reasoning_first":
        u = r.get("usage") or {}
        print(f"  {src[r['pair_id']]:22s} finish={r['finish_reason']:7s} out_tokens={u.get('completion_tokens')}")
        print(f"     ...{r['response'][-160:]!r}")
