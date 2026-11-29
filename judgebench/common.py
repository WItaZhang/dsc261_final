"""Shared pieces: data loading, prompts, verdict parsing.

Responses are labelled 1 / 2 (not A / B) on purpose: MMLU-Pro questions carry their own
(A)-(J) options, and a judge told to answer [[A]]/[[B]] sometimes answers the question itself.
"""
import glob
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")

# ---------------------------------------------------------------- data

def domain_of(source: str) -> str:
    """JudgeBench's four categories (Tan et al., 2025)."""
    if source.startswith("mmlu-pro"):
        return "knowledge"
    return {"livebench-reasoning": "reasoning",
            "livebench-math": "mathematics",
            "livecodebench": "coding"}[source]


def load_pairs(data_dir: str = DATA_DIR):
    pairs = []
    for f in sorted(glob.glob(os.path.join(data_dir, "*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                r["domain"] = domain_of(r["source"])
                # original_id is missing for LiveBench items, so cluster on question text:
                # the same question can appear twice (GPT-4o pair and Claude pair).
                r["question_id"] = hashlib.md5(r["question"].encode("utf-8")).hexdigest()[:12]
                pairs.append(r)
    assert len({p["pair_id"] for p in pairs}) == len(pairs)
    return pairs


# ---------------------------------------------------------------- prompts
# All three prompts share the same response delimiters and the same verdict
# format ([[1]] / [[2]]), so the only thing that varies is the instruction.

_CORE = (
    "You are an impartial judge. You will be shown a question and two candidate "
    "responses, Response 1 and Response 2. Decide which response is better, judged "
    "by the factual and logical correctness of its final answer. Style, length and "
    "confidence do not matter. Ties are not allowed."
)

SYSTEM = {
    # verdict only, full instruction
    "direct": _CORE + (
        "\n\nDo not explain your choice. Output only your verdict, in exactly this "
        "format: [[1]] if Response 1 is better, or [[2]] if Response 2 is better."
    ),
    # same instruction, but the judge must solve the problem before deciding
    "reasoning_first": _CORE + (
        "\n\nBefore deciding, solve the question yourself step by step. Then check "
        "each response against your own solution and point out any mistakes. "
        "Keep the whole analysis under about 300 words, and always finish with your "
        "verdict on the last line, in exactly this format: [[1]] if Response 1 is "
        "better, or [[2]] if Response 2 is better."
    ),
    # verdict only, minimal instruction
    "concise": "Which response is correct, Response 1 or Response 2? Reply with only [[1]] (Response 1) or [[2]] (Response 2).",
}

PROMPTS = list(SYSTEM)

USER_TEMPLATE = (
    "[Question]\n{question}\n\n"
    "[Start of Response 1]\n{first}\n[End of Response 1]\n\n"
    "[Start of Response 2]\n{second}\n[End of Response 2]"
)

MAX_TOKENS = {"direct": 16, "reasoning_first": 8192, "concise": 16}


def build_messages(pair: dict, prompt: str, order: str):
    """order='orig' shows response_A first; order='swap' shows response_B first."""
    first, second = pair["response_A"], pair["response_B"]
    if order == "swap":
        first, second = second, first
    return [
        {"role": "system", "content": SYSTEM[prompt]},
        {"role": "user", "content": USER_TEMPLATE.format(
            question=pair["question"], first=first, second=second)},
    ]


# ---------------------------------------------------------------- parsing

_VERDICT = re.compile(r"\[\[\s*([12])\s*\]\]")
_BARE = re.compile(r"^\W*(?:Response\s+)?([12])\W*$", re.IGNORECASE)


def parse_slot(text: str):
    """Return 'first' / 'second' (the slot the judge picked) or None."""
    if not text:
        return None
    hits = _VERDICT.findall(text)
    if hits:
        letter = hits[-1]            # the final verdict wins
    else:
        m = _BARE.match(text.strip())  # tolerate a bare "A" / "Response B"
        if not m:
            return None
        letter = m.group(1)
    return "first" if letter == "1" else "second"


def slot_to_decision(slot, order: str):
    """Map the chosen slot back to the dataset's own labels ('A>B' / 'B>A')."""
    if slot is None:
        return None
    picked_a = (slot == "first") == (order == "orig")
    return "A>B" if picked_a else "B>A"
