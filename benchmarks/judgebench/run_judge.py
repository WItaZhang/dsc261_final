"""Run a DeepSeek judge on JudgeBench.

Design (per judge model):  3 prompts x {orig, swap} x 620 pairs      = 3,720 calls
                           + 1 repeat of orig order for each prompt  = 1,860 calls
The repeat is the noise floor against which order/prompt effects are compared.

    export DEEPSEEK_API_KEY=...
    python run_judge.py --limit 20            # smoke test (~120 calls)
    python run_judge.py                       # full run, resumable

Raw judgments are appended to results/<tag>/judgments.jsonl; rerunning skips
anything already there, so an interrupted run just continues.
"""
import argparse
import asyncio
import datetime as dt
import json
import os
import random

from common import (HERE, MAX_TOKENS, PROMPTS, SYSTEM, USER_TEMPLATE,
                    build_messages, load_pairs, parse_slot, slot_to_decision)


def plan(pairs, prompts, repeats):
    """(pair, prompt, order, rep). rep 0 exists for both orders; extra reps are orig only."""
    for p in pairs:
        for prompt in prompts:
            yield p, prompt, "orig", 0
            yield p, prompt, "swap", 0
            for rep in range(1, repeats + 1):
                yield p, prompt, "orig", rep


def key_of(pair_id, prompt, order, rep):
    return f"{pair_id}|{prompt}|{order}|{rep}"


# ------------------------------------------------------------ backends

class DeepSeekJudge:
    def __init__(self, args):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                                  base_url=args.base_url, timeout=args.timeout)
        self.args = args

    async def __call__(self, pair, prompt, order, rep):
        a = self.args
        max_tokens = MAX_TOKENS[prompt] + (a.thinking_budget if a.thinking == "enabled" else 0)
        resp = await self.client.chat.completions.create(
            model=a.model,
            messages=build_messages(pair, prompt, order),
            temperature=a.temperature,
            max_tokens=max_tokens,
            extra_body={"thinking": {"type": a.thinking}},
        )
        msg = resp.choices[0].message
        return {
            "response": msg.content or "",
            "reasoning_content": getattr(msg, "reasoning_content", None),
            "finish_reason": resp.choices[0].finish_reason,
            "usage": resp.usage.model_dump() if resp.usage else None,
            "served_model": resp.model,
        }


class MockJudge:
    """Offline judge with known properties, for testing the pipeline end to end.

    Each pair has a latent margin m; the judge sees m + first-slot bias + noise.
    Truth: accuracy differs by prompt, there is a first-position bias, and
    repeats disagree only through the small per-call noise.
    """
    SKILL = {"direct": 0.45, "reasoning_first": 0.95, "concise": 0.35}
    BIAS = {"direct": 0.50, "reasoning_first": 0.15, "concise": 0.60}

    def __init__(self, args):
        self.seed = args.seed

    async def __call__(self, pair, prompt, order, rep):
        shared = random.Random(f"{self.seed}|{pair['pair_id']}").gauss(0, 1)       # pair difficulty
        own = random.Random(f"{self.seed}|{pair['pair_id']}|{prompt}").gauss(0, 1)  # prompt-specific
        call = random.Random(f"{self.seed}|{pair['pair_id']}|{prompt}|{order}|{rep}").gauss(0, 0.25)
        evidence_for_correct = self.SKILL[prompt] + 0.8 * shared + 0.6 * own
        correct_is_a = pair["label"] == "A>B"
        correct_first = correct_is_a == (order == "orig")
        score_first = (evidence_for_correct if correct_first else -evidence_for_correct)
        score_first += self.BIAS[prompt] + call
        text = "[[1]]" if score_first > 0 else "[[2]]"
        if prompt == "reasoning_first":
            text = "Let me solve it first... (mock analysis)\nVerdict: " + text
        return {"response": text, "reasoning_content": None, "finish_reason": "stop",
                "usage": None, "served_model": "mock"}


# ------------------------------------------------------------ main loop

async def main(args):
    pairs = load_pairs(args.data_dir)
    if args.limit:
        random.Random(args.seed).shuffle(pairs)
        pairs = pairs[:args.limit]

    tag = args.tag or ("mock" if args.mock else
                       args.model + ("-thinking" if args.thinking == "enabled" else ""))
    out_dir = os.path.join(args.out_dir, tag)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "judgments.jsonl")

    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                done.add(key_of(r["pair_id"], r["prompt"], r["order"], r["rep"]))

    todo = [t for t in plan(pairs, args.prompts, args.repeats)
            if key_of(t[0]["pair_id"], *t[1:]) not in done]
    print(f"{len(done)} judgments already saved, {len(todo)} to run -> {out_path}")

    with open(os.path.join(out_dir, "config.json"), "w", encoding="utf-8") as fh:
        json.dump({"args": vars(args), "system_prompts": SYSTEM, "user_template": USER_TEMPLATE,
                   "max_tokens": MAX_TOKENS}, fh, indent=2, ensure_ascii=False)
    if not todo:
        return

    judge = MockJudge(args) if args.mock else DeepSeekJudge(args)
    sem = asyncio.Semaphore(args.concurrency)
    lock = asyncio.Lock()
    counts = {"ok": 0, "unparsed": 0, "failed": 0}

    async def one(pair, prompt, order, rep, fh):
        async with sem:
            out, err = None, None
            for attempt in range(args.retries):
                try:
                    out = await judge(pair, prompt, order, rep)
                    break
                except Exception as e:  # rate limit, timeout, 5xx ...
                    err = repr(e)
                    await asyncio.sleep(min(60, 2 ** attempt) + random.random())
            if out is None:
                counts["failed"] += 1      # not written, so a rerun retries it
                print("FAILED", pair["pair_id"], prompt, order, rep, err)
                return
        slot = parse_slot(out["response"])
        decision = slot_to_decision(slot, order)
        rec = {
            "pair_id": pair["pair_id"], "prompt": prompt, "order": order, "rep": rep,
            "slot": slot, "decision": decision, "label": pair["label"],
            "correct": decision == pair["label"],
            "judge_model": args.model, "thinking": args.thinking,
            "temperature": args.temperature,
            "time_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            **out,
        }
        async with lock:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            counts["ok" if slot else "unparsed"] += 1
            n = sum(counts.values())
            if n % 200 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)}  {counts}")

    with open(out_path, "a", encoding="utf-8") as fh:
        await asyncio.gather(*(one(*t, fh) for t in todo))
    if counts["failed"]:
        print(f"{counts['failed']} calls failed after retries; rerun the same command to fill them in.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="deepseek-flash", help="deepseek-flash | deepseek-v4-pro")
    ap.add_argument("--thinking", default="disabled", choices=["disabled", "enabled"],
                    help="keep disabled: with hidden thinking the 'direct' prompt is no longer direct")
    ap.add_argument("--thinking-budget", type=int, default=8192,
                    help="extra max_tokens when thinking is enabled")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--prompts", nargs="+", default=PROMPTS, choices=PROMPTS)
    ap.add_argument("--repeats", type=int, default=1, help="extra repeats of the orig order (noise floor)")
    ap.add_argument("--limit", type=int, default=0, help="random subset of pairs, for smoke tests")
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--retries", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--base-url", default="https://api.deepseek.com")
    ap.add_argument("--data-dir", default=os.path.join(HERE, "data"))
    ap.add_argument("--out-dir", default=os.path.join(HERE, "results"))
    ap.add_argument("--tag", default="", help="results subfolder name (default: model name)")
    ap.add_argument("--mock", action="store_true", help="offline simulated judge, no API calls")
    asyncio.run(main(ap.parse_args()))
