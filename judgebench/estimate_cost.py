"""Estimate DeepSeek API cost for the JudgeBench design from the real prompts.

Input size is exact in characters (the actual messages are built for every call);
tokens are chars / CHARS_PER_TOKEN. Output size for reasoning_first is taken from
the GPT-4o Arena-Hard judgments released with JudgeBench (mean ~3,100 chars).
After a real run, analyze.py prints the true billed cost from the API's usage field.
"""
from common import PROMPTS, build_messages, load_pairs
from pricing import PEAK, cost_usd

OVERHEAD = 12                                    # chat-format tokens per call
OUT_CHARS = {"direct": 5, "reasoning_first": 3100, "concise": 5}   # central
THINK_TOKENS = 1500                              # hidden reasoning per call if thinking is on (a guess)

pairs = load_pairs()

def tokens(repeats, cpt, out_scale=1.0, thinking=False):
    tin = tout = calls = 0
    for prompt in PROMPTS:
        chars = sum(len(m["content"]) for p in pairs for o in ("orig", "swap")
                    for m in build_messages(p, prompt, o))        # both orders
        chars_orig = sum(len(m["content"]) for p in pairs for m in build_messages(p, prompt, "orig"))
        n = len(pairs) * (2 + repeats)
        tin += (chars + repeats * chars_orig) / cpt + n * OVERHEAD
        per_out = max(4, OUT_CHARS[prompt] / cpt) * (out_scale if prompt == "reasoning_first" else 1)
        tout += n * (per_out + (THINK_TOKENS if thinking else 0))
        calls += n
    return calls, tin, tout

print(f"{'scenario':<52}{'calls':>6}{'in Mtok':>9}{'out Mtok':>9}   "
      + "".join(f"{m.replace('deepseek-','') + ' ' + t:>15}" for m in PEAK for t in ("off-peak", "peak")))
for name, kw in [
    ("core: 3 prompts x 2 orders", dict(repeats=0, cpt=3.5)),
    ("default: core + 1 rerun (what run_judge.py does)", dict(repeats=1, cpt=3.5)),
    ("default, pessimistic (3 chars/tok, 2x longer reasoning)", dict(repeats=1, cpt=3.0, out_scale=2.0)),
    ("default, optimistic (4 chars/tok)", dict(repeats=1, cpt=4.0)),
    ("default with thinking mode ON (not recommended)", dict(repeats=1, cpt=3.5, thinking=True)),
]:
    calls, tin, tout = tokens(**kw)
    costs = "".join(f"{'$%.2f' % cost_usd(m, 0, tin, tout, pk):>15}" for m in PEAK for pk in (False, True))
    print(f"{name:<52}{calls:>6}{tin/1e6:>9.2f}{tout/1e6:>9.2f}   {costs}")
c = {p: sum(len(m["content"]) for q in pairs for m in build_messages(q, p, "orig")) / len(pairs) for p in PROMPTS}
print("\nmean input chars per call:", {k: round(v) for k, v in c.items()})
