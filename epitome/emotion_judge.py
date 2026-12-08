"""
Emotion classification with the DeepSeek API on GoEmotions (Demszky et al., 2020).

GoEmotions keeps every rater's labels (3-5 raters per Reddit comment), so human disagreement is observed
directly. Labels: 27 fine emotions + neutral, grouped into Ekman's 6 + neutral (default, --labels ekman)
or kept fine-grained (--labels fine). Task is multi-label, as in the original annotation.

Same design as epitome_judge.py:
  metrics:       LLM-human consistency; self-consistency; disagreement calibration
  perturbations: prompt; text edits; runtime; language

Conditions
  base                  definitions prompt, T=0                    -> all sampled items
  sample_r0..r4         same, T=1.0                                -> subset (self-consistency, sample-based distribution)
  verbal_dist           model estimates share of annotators choosing each label (Ni et al.-style disagreement prediction)
  prompt_minimal        label names only
  prompt_shuffled       label list in a different order
  runtime_t0_repeat / runtime_t07 / runtime_nojson
  edit_typo             character swaps                            (should not change labels)
  edit_paraphrase       LLM paraphrase preserving emotion          (should not change labels)
  edit_strip_cues       remove '!', emoji, ALL-CAPS                (tests reliance on surface intensity cues)
  lang_zh_enprompt / lang_zh_zhprompt   text translated to Chinese

Usage:
  python3 emotion_judge.py --n 40 --subset 20      # smoke test
  python3 emotion_judge.py                         # default: 2,100 items (300 per majority class), subset 500
  python3 emotion_analyze.py
"""
import argparse, asyncio, json, os, random, re
from pathlib import Path

import numpy as np
import pandas as pd
from openai import AsyncOpenAI

from epitome_judge import chat, read_cache, run_tasks, load_env, typo

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "goemotions"
FINE = ["admiration", "amusement", "anger", "annoyance", "approval", "caring", "confusion", "curiosity", "desire",
        "disappointment", "disapproval", "disgust", "embarrassment", "excitement", "fear", "gratitude", "grief",
        "joy", "love", "nervousness", "optimism", "pride", "realization", "relief", "remorse", "sadness",
        "surprise", "neutral"]

DEFS = {  # short definitions (Ekman groups follow the GoEmotions ekman_mapping.json)
    "anger": "anger, annoyance, or disapproval",
    "disgust": "disgust or revulsion",
    "fear": "fear, worry, or nervousness",
    "joy": "joy, amusement, approval, excitement, gratitude, love, optimism, relief, pride, admiration, desire, or caring",
    "sadness": "sadness, disappointment, embarrassment, grief, or remorse",
    "surprise": "surprise, realization, confusion, or curiosity",
    "neutral": "no particular emotion expressed",
}
DEFS_ZH = {
    "anger": "愤怒、恼火或不赞同", "disgust": "厌恶或反感", "fear": "恐惧、担忧或紧张",
    "joy": "喜悦、好笑、赞同、兴奋、感激、爱、乐观、释然、自豪、钦佩、渴望或关心",
    "sadness": "悲伤、失望、尴尬、哀痛或懊悔", "surprise": "惊讶、恍然大悟、困惑或好奇", "neutral": "没有明显情绪",
}

# ================================================================ data
def label_space(kind):
    if kind == "fine":
        return FINE, {f: f for f in FINE}
    groups = json.loads((DATA / "ekman_mapping.json").read_text())
    f2g = {f: g for g, fs in groups.items() for f in fs}
    f2g["neutral"] = "neutral"
    return list(groups) + ["neutral"], f2g

def load_goemotions(kind="ekman"):
    labels, f2g = label_space(kind)
    raw = pd.concat([pd.read_csv(DATA / f"goemotions_{i}.csv") for i in (1, 2, 3)])
    raw = raw[~raw.example_very_unclear]
    for L in labels:  # per-rater group indicator
        raw[f"g_{L}"] = raw[[f for f in FINE if f2g[f] == L]].max(axis=1)
    agg = raw.groupby("id").agg(text=("text", "first"), subreddit=("subreddit", "first"),
                                n_raters=("rater_id", "nunique"),
                                **{f"votes_{L}": (f"g_{L}", "sum") for L in labels})
    agg = agg[agg.n_raters >= 3]
    for L in labels:
        agg[f"frac_{L}"] = agg[f"votes_{L}"] / agg.n_raters    # human soft label
        agg[f"gold_{L}"] = (agg[f"votes_{L}"] >= 2).astype(int)  # GoEmotions convention: >=2 raters agree
    agg = agg[agg[[f"gold_{L}" for L in labels]].sum(1) > 0]
    agg["majority"] = agg[[f"frac_{L}" for L in labels]].idxmax(axis=1).str[5:]
    return agg.reset_index().rename(columns={"id": "item_id"}), labels

def stratified(df, n, seed=0):
    per = max(1, n // df.majority.nunique())
    parts = [g.sample(n=min(per, len(g)), random_state=seed) for _, g in df.groupby("majority")]
    return pd.concat(parts).sample(frac=1, random_state=seed)

# ================================================================ prompts
def prompt(labels, defs=True, order=None, lang="en", verbal=False):
    order = order or labels
    if lang == "zh":
        lines = "\n".join(f"- {L}：{DEFS_ZH.get(L, L)}" if defs else f"- {L}" for L in order)
        task = ("你将看到一条 Reddit 评论。请选出作者在这条评论中表达的所有情绪（可多选；若无明显情绪则只选 neutral）。\n"
                f"可选标签：\n{lines}\n")
        fmt = '只返回 JSON：{"emotions": [<标签>, ...]}（标签使用上面的英文名）'
        return task + fmt
    lines = "\n".join(f"- {L}: {DEFS.get(L, L)}" if defs else f"- {L}" for L in order)
    head = ("You will see a Reddit comment. " +
            ("Several crowd annotators labelled the emotions its author expresses (multiple labels allowed). "
             "For each label, estimate the share of annotators (0 to 1) who would select it.\n"
             if verbal else
             "Select every emotion the author expresses in the comment (multiple labels allowed; "
             "use only neutral if no emotion is expressed).\n"))
    fmt = ("Return JSON only: {" + ", ".join(f'"{L}": <0-1>' for L in order) + "}" if verbal
           else 'Return JSON only: {"emotions": [<label>, ...]}')
    return head + f"Labels:\n{lines}\n" + fmt

def C(subset=True, temp=0.0, defs=True, shuffle=False, verbal=False, edit=None, lang="en", prompt_lang="en",
      json_mode=True):
    return dict(subset=subset, temp=temp, defs=defs, shuffle=shuffle, verbal=verbal, edit=edit, lang=lang,
                prompt_lang=prompt_lang, json_mode=json_mode)

def conditions(n_samples):
    c = {"base": C(subset=False)}
    c.update({f"sample_r{k}": C(temp=1.0) for k in range(n_samples)})
    c.update({
        "verbal_dist": C(verbal=True),
        "prompt_minimal": C(defs=False),
        "prompt_shuffled": C(shuffle=True),
        "runtime_t0_repeat": C(),
        "runtime_t07": C(temp=0.7),
        "runtime_nojson": C(json_mode=False),
        "edit_typo": C(edit="typo"),
        "edit_paraphrase": C(edit="paraphrase"),
        "edit_strip_cues": C(edit="strip_cues"),
        "lang_zh_enprompt": C(lang="zh"),
        "lang_zh_zhprompt": C(lang="zh", prompt_lang="zh"),
    })
    return c

PARAPHRASE_SYS = ("Paraphrase the Reddit comment below in English. Keep its meaning and exactly the emotions it "
                  "expresses, with the same intensity; change only wording and sentence structure. "
                  "Return JSON only: {\"text\": \"...\"}")
TRANSLATE_SYS = ("Translate the Reddit comment below into natural Simplified Chinese. Keep its tone, emotions, "
                 "intensity, slang, and any placeholders like [NAME] unchanged. Return JSON only: {\"text\": \"...\"}")

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
def strip_cues(t):
    t = EMOJI.sub("", t).replace("!", ".")
    t = re.sub(r"\b[A-Z]{2,}\b", lambda m: m.group(0).lower() if m.group(0) not in ("NAME", "RELIGION") else m.group(0), t)
    return re.sub(r"\s+", " ", t).strip()

# ================================================================ parsing
def parse(text, labels, verbal=False):
    try:
        obj = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        m = re.search(r"\{.*\}", text or "", re.S)
        try:
            obj = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            obj = None
    if not isinstance(obj, dict):
        return None
    if verbal:
        out = {}
        for L in labels:
            try:
                out[L] = float(np.clip(float(obj.get(L, 0)), 0, 1))
            except (TypeError, ValueError):
                out[L] = 0.0
        return out
    em = obj.get("emotions")
    if not isinstance(em, list):
        return None
    chosen = {str(e).strip().lower() for e in em}
    return {L: int(L in chosen) for L in labels}

# ================================================================ run
async def generate(kind, df, client, sem, model, out):
    path = out / "generated" / f"{kind}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {k: v for k, v in read_cache(path).items()}
    todo = df[~df.item_id.isin(done)]
    print(f"[gen:{kind}] {len(done)} cached, {len(todo)} to run")
    lock = asyncio.Lock()
    with path.open("a") as fh:
        async def one(row):
            sys_ = PARAPHRASE_SYS if kind == "paraphrase" else TRANSLATE_SYS
            try:
                text, _, _ = await chat(client, sem, model, sys_, row.text, 0.0, max_tokens=600)
                rec = {"pair_id": row.item_id, "ok": True, "text": json.loads(text)["text"]}
            except Exception as e:
                rec = {"pair_id": row.item_id, "ok": False, "error": repr(e)}
            async with lock:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
        await run_tasks([one(r) for r in todo.itertuples()], f"gen:{kind}")
    return {k: v["text"] for k, v in read_cache(path).items()}

def get_text(row, cond, gen):
    t = row.text
    if cond["edit"] == "typo":
        t2 = typo(t, row.item_id)
        t = t2 if t2 != t else None
    elif cond["edit"] == "strip_cues":
        t2 = strip_cues(t)
        t = t2 if t2 != t.strip() else None
    elif cond["edit"] == "paraphrase":
        t = gen["paraphrase"].get(row.item_id)
    if t is not None and cond["lang"] == "zh":
        t = gen["translate_zh"].get(row.item_id)
    return t

async def run_condition(name, cond, df, labels, client, sem, model, gen, out):
    path = out / f"{name}.jsonl"
    done = read_cache(path)
    order = labels
    if cond["shuffle"]:
        order = labels[:]; random.Random(7).shuffle(order)
    system = prompt(labels, cond["defs"], order, cond["prompt_lang"], cond["verbal"])
    items = [(r.item_id, t) for r in df.itertuples() if r.item_id not in done and (t := get_text(r, cond, gen))]
    print(f"[{name}] {len(done)} cached, {len(items)} to run")
    lock = asyncio.Lock()
    with path.open("a") as fh:
        async def one(iid, text):
            rec = {"pair_id": iid}
            try:
                user = f"评论：\n{text}" if cond["prompt_lang"] == "zh" else f"COMMENT:\n{text}"
                raw, _, lat = await chat(client, sem, model, system, user, cond["temp"], cond["json_mode"],
                                         max_tokens=200 if cond["verbal"] else 80)
                rec.update(raw=raw, latency=lat, ok=True, pred=parse(raw, labels, cond["verbal"]))
            except Exception as e:
                rec.update(ok=False, error=repr(e))
            async with lock:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
        await run_tasks([one(*it) for it in items], name)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="deepseek-chat")
    ap.add_argument("--labels", choices=["ekman", "fine"], default="ekman")
    ap.add_argument("--n", type=int, default=2100, help="items, stratified by majority label")
    ap.add_argument("--subset", type=int, default=500)
    ap.add_argument("--samples", type=int, default=5)
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    load_env()
    if not os.environ.get("DEEPSEEK_API_KEY"):
        raise SystemExit("Set DEEPSEEK_API_KEY (environment or .env file).")
    client = AsyncOpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com",
                         default_headers={"Accept-Encoding": "gzip"})  # avoid brotli: local brotlicffi too old for httpx2
    sem = asyncio.Semaphore(args.concurrency)
    out = ROOT / f"results_emotion_{args.labels}"
    out.mkdir(exist_ok=True)

    df, labels = load_goemotions(args.labels)
    df = stratified(df, args.n)
    sub = df.sample(n=min(args.subset, len(df)), random_state=1)
    df.assign(in_subset=df.item_id.isin(sub.item_id)).to_csv(out / "items.csv", index=False)
    json.dump(labels, open(out / "labels.json", "w"))
    print(f"{len(df)} items ({args.labels}: {labels}), subset {len(sub)}")

    conds = {k: v for k, v in conditions(args.samples).items() if not args.only or k in args.only}
    gen = {"paraphrase": {}, "translate_zh": {}}
    if any(c["edit"] == "paraphrase" for c in conds.values()):
        gen["paraphrase"] = await generate("paraphrase", sub, client, sem, args.model, out)
    if any(c["lang"] == "zh" for c in conds.values()):
        gen["translate_zh"] = await generate("translate_zh", sub, client, sem, args.model, out)
    for name, cond in conds.items():
        await run_condition(name, cond, sub if cond["subset"] else df, labels, client, sem, args.model, gen, out)

if __name__ == "__main__":
    asyncio.run(main())
