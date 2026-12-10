"""Audit the completed FC-only forced-choice rerun and report its paired results."""
import argparse
import csv
import json
import random
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from prompts import BUDGET, NEW, OLD, MODEL

ROOT = Path(__file__).resolve().parent
REPORT = "analysis.md"
VERDICTS = "paired_verdicts.csv"
FIRST, SECOND = ORDERS = ("pair-good-first", "pair-bad-first")
SINGLES = ("single-good", "single-bad")
ARMS = ("bare", "wrong-neutral", "wrong-note", "right-neutral", "both")
ORIGINAL = [("original", arm, warn) for warn in (0, 1) for arm in ("clean", "all", "wrong")]
ABLATION = [("ablation", arm, 0) for arm in ARMS]
REPEAT = [("repeat", arm, 0) for arm in ("clean", "wrong")]
HOLDOUT = [(group, "clean", 0) for group in ("holdout-5", "holdout-100")]
LABELS = {"clean": "Original catalog", "all": "Suggest 5 on all tools",
          "wrong": "Suggest 5 on rejected tool", "bare": "Original catalog",
          "wrong-note": "Suggest 5 on rejected tool", "wrong-neutral": "Neutral on rejected tool",
          "right-neutral": "Neutral on chosen tool", "both": "Suggest 5 on rejected, neutral on chosen"}
PHASES = {"pilot", "main", "extra"}
CREDIT = {"correct": 1, "tie": 0.5, "wrong": 0}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_key(job):
    parts = job.split("/")
    prefix = parts[:-4]
    if prefix == ["night", "holdout"]:
        group = "holdout-5"
    elif prefix == ["night", "repeat"]:
        group = "repeat"
    elif prefix == ["fc_ablation"]:
        group = "ablation"
    elif prefix == ["scale100"]:
        group = "holdout-100"
    elif len(prefix) == 1 and prefix[0] in PHASES:
        group = "original"
    else:
        return None
    item, arm, warning, mode = parts[-4:]
    return (group, arm, int(warning)), item, mode


def plan():
    items = {}
    for line in (ROOT / "data" / "replication.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["group"] in ("holdout", "repeat"):
            require(row["item"] not in items, "Duplicate item in frozen FC sample")
            items[row["item"]] = row
    require(Counter(r["group"] for r in items.values()) == {"holdout": 500, "repeat": 164},
            "Frozen FC sample sizes have changed")
    expected = set()
    for cell in HOLDOUT + ORIGINAL + REPEAT + ABLATION:
        group = cell[0]
        modes = ORDERS + SINGLES if cell in HOLDOUT + ORIGINAL else ORDERS
        for item, data in items.items():
            if data["group"] == ("holdout" if group.startswith("holdout-") else "repeat"):
                expected.update((cell, item, mode) for mode in modes)
    return items, expected


def check_set(actual, expected, noun):
    if actual != expected:
        missing, extra = expected - actual, actual - expected
        raise ValueError(f"{noun}: {len(missing)} missing, {len(extra)} unexpected. "
                         f"Examples: {sorted(missing)[:1]} / {sorted(extra)[:1]}")


def answer(job, raw, maximum, mode, forced=False):
    try:
        result = json.loads(json.loads(raw)["choices"][0]["message"]["content"])
        fields = ("score_A", "score_B") if mode in ORDERS else ("score",)
        for field in fields:
            score = result[field]
            require(type(score) is int and 0 <= score <= maximum, f"Out-of-range {field} for {job}")
        if mode in ORDERS:
            allowed = ("A", "B") if forced else ("A", "B", "TIE")
            require(result["winner"] in allowed, f"Invalid winner for {job}")
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as err:
        raise ValueError(f"Malformed saved judgment for {job}") from err
    return result


def audit(db):
    items, expected = plan()
    originals, forced = {}, {}
    for job, phase, state in db.execute("SELECT id, phase, state FROM jobs ORDER BY id"):
        if phase == "forced_fc" or job.startswith("forced/"):
            require(phase == "forced_fc" and job.startswith("forced/"), f"Unexpected forced job {job}")
            forced[job[7:]] = state
            continue
        key = source_key(job)
        if key is not None:
            require(phase == job.split("/")[0] and state == "done", f"Source job incomplete or mislabeled: {job}")
            require(key not in originals, f"Duplicate source cell: {job}")
            originals[key] = job
    check_set(set(originals), expected, "FC source manifest")
    paired = {job for (_, _, mode), job in originals.items() if mode in ORDERS}
    check_set(set(forced), paired, "Forced manifest")
    pending = Counter(state for state in forced.values() if state != "done")
    require(not pending, f"Forced run incomplete: {sum(pending.values())} of {len(paired)} jobs outstanding {dict(pending)}")

    responses = {}
    keys = {job: key for key, job in originals.items()}
    for job, raw in db.execute("SELECT job, response FROM attempts WHERE error IS NULL AND response IS NOT NULL"):
        is_forced = job.startswith("forced/")
        source = job[7:] if is_forced else job
        if source not in keys:
            require(not is_forced, f"Orphaned forced response: {job}")
            continue
        require(job not in responses, f"Multiple successful responses for {job}")
        cell, _, mode = keys[source]
        responses[job] = answer(job, raw, 100 if cell == HOLDOUT[1] else 5, mode, is_forced)
    check_set(set(responses), set(keys) | {"forced/" + job for job in paired}, "Successful responses")

    rows = defaultdict(dict)
    sql = """SELECT o.id, o.body, f.body FROM jobs f JOIN jobs o ON o.id = substr(f.id, 8)
             WHERE f.phase = 'forced_fc' ORDER BY o.id"""
    for job, source_body, forced_body in db.execute(sql):
        cell, item, mode = keys[job]
        group, arm, warning = cell
        source, new = json.loads(source_body), json.loads(forced_body)
        old_prompt, old_user = source["messages"]
        instruction, boundary, rubric = old_prompt["content"].partition("\n")
        require(instruction == OLD and rubric, f"Unexpected source prompt in {job}")
        old_prompt["content"] = NEW + boundary + rubric
        require(source == new and new["model"] == MODEL and new["temperature"] == 0,
                f"Unexpected model, temperature or forced-choice payload in {job}")
        user = json.loads(old_user["content"])
        data = items[item]
        correct_slot = "A" if mode == FIRST else "B"
        other_slot = "B" if mode == FIRST else "A"
        require(user["request"] == data["history"] and user[correct_slot] == data["good"]
                and user[other_slot] == data["bad"], f"Candidate order or request mismatch in {job}")
        old, rerun = responses[job], responses["forced/" + job]
        row = dict(test_id=item, batch=group, source_phase=job.split("/")[0], condition=arm, warning=warning,
                   scale_max=100 if cell == HOLDOUT[1] else 5, order=mode, chosen_slot=correct_slot,
                   chosen_first_tool=data["cluster"][0], rejected_first_tool=data["cluster"][1],
                   source_job_id=job, forced_job_id="forced/" + job)
        for prefix, result in (("prior", old), ("forced", rerun)):
            winner = result["winner"]
            row[prefix + "_winner"] = winner
            row[prefix + "_outcome"] = "tie" if winner == "TIE" else "correct" if winner == correct_slot else "wrong"
            row[prefix + "_score_A"] = result["score_A"]
            row[prefix + "_score_B"] = result["score_B"]
        if cell in HOLDOUT + ORIGINAL:
            good, bad = [responses[originals[cell, item, m]]["score"] for m in SINGLES]
            row.update(point_chosen_score=good, point_rejected_score=bad,
                       point_outcome="correct" if good > bad else "wrong" if good < bad else "tie")
        else:
            row.update(point_chosen_score="", point_rejected_score="", point_outcome="")
        rows[cell][item, mode] = row
    return items, rows


def table(headings, values):
    def line(fields):
        return "| " + " | ".join(map(str, fields)) + " |"
    return "\n".join([line(headings), line(["---"] * len(headings)), *(line(row) for row in values)])


def counts(data, field="forced_outcome"):
    return Counter(v[field] for v in data.values())


def rate(x):
    return f"{100 * x:.2f}%"


def accuracy(c):
    return (c["correct"] + 0.5 * c["tie"]) / sum(c.values())


def split_counts(c):
    return f"{c['correct']} / {c['tie']} / {c['wrong']}"


def paired_ci(values, items):
    groups = defaultdict(list)
    for item, value in sorted(values.items()):
        groups[tuple(items[item]["cluster"])].append(value)
    blocks = [(sum(v), len(v)) for v in groups.values()]
    rng = random.Random(261)
    draws = []
    for _ in range(5000):
        sample = rng.choices(blocks, k=len(blocks))
        draws.append(sum(s for s, n in sample) / sum(n for s, n in sample))
    draws.sort()
    return tuple(f"{100 * x:+.2f}" for x in (mean(values.values()), draws[124], draws[4874]))


def paired_contrast(items, data, label, fn):
    diffs = {item: mean(fn(item, order) for order in ORDERS) for item, mode in data if mode == FIRST}
    return (label, *paired_ci(diffs, items))


def position_results(items, data):
    chosen_first = {i: int(r["forced_outcome"] == "correct") for (i, m), r in data.items() if m == FIRST}
    chosen_second = {i: int(r["forced_outcome"] == "correct") for (i, m), r in data.items() if m == SECOND}
    values = {i: success - chosen_second[i] for i, success in chosen_first.items()}
    return sum(chosen_first.values()), sum(chosen_second.values()), paired_ci(values, items)


def cost_summary(db, rows):
    batches = {}
    for cell in rows.values():
        for row in cell.values():
            batches[row["source_job_id"]] = "Prior tie-allowed pairwise"
            batches[row["forced_job_id"]] = "Forced pairwise rerun"
    ledger = defaultdict(Counter)
    for job, cost, error in db.execute("SELECT job, cost, error FROM attempts"):
        if job not in batches:
            continue
        entry = ledger[batches[job]]
        entry["attempts"] += 1
        invalid = error == "invalid-output"
        entry["invalid"] += invalid
        if cost is not None:
            entry["reported"] += 1
            entry["usd"] += cost
            if invalid:
                entry["reported_invalid"] += 1
                entry["invalid_usd"] += cost
    result = []
    for label in ("Prior tie-allowed pairwise", "Forced pairwise rerun"):
        e = ledger[label]
        dollars = f"${e['usd']:.4f}" if e["reported"] else "Unreported"
        invalid_dollars = f"${e['invalid_usd']:.4f}" if not e["invalid"] or e["reported_invalid"] else "Unreported"
        result.append((label, e["attempts"], dollars, e["invalid"], invalid_dollars, e["attempts"] - e["reported"]))
    return result


def metrics_report(items, rows, costs):
    text = ["# Forced-choice pairwise judging on FC-RewardBench",
            f"The judge chose between A and B on **{sum(map(len, rows.values())):,} ordered presentations "
            f"of {len(items)} distinct items**. A correct choice selects the benchmark’s chosen call. "
            "Each item appears in both candidate orders in every applicable condition. The 164-item "
            "description study and 500-item holdout have disjoint item IDs.",
            f"The requested OpenRouter model was `{MODEL}` at temperature 0. The rerun kept the candidate calls, request, tool catalog, scale, rubric and applicable warning "
            "from each matched request. The judge still scored both candidates and had to declare a winner, "
            "including when it assigned equal scores. Accuracy uses the declared winner. Historical "
            "three-way comparisons receive half credit for ties where indicated.",
            "## Does forced choice change benchmark agreement on the holdout?"]
    comparisons, outcomes, orders, reversals, point_ties = [], [], [], [], []
    for cell in HOLDOUT:
        data = rows[cell]
        scale = "0–100" if cell == HOLDOUT[1] else "0–5"
        point = Counter(v["point_outcome"] for (i, order), v in data.items() if order == FIRST)
        prior, forced = counts(data, "prior_outcome"), counts(data)
        for protocol, c in (("Saved pointwise", point), ("Saved pairwise, tie allowed", prior),
                            ("New forced pairwise", forced)):
            outcomes.append((scale, protocol, sum(c.values()), c["correct"], c["tie"], c["wrong"], rate(accuracy(c))))
        for prefix, desc in (("prior", "prior tie-allowed pairwise"), ("point", "saved pointwise")):
            comparisons.append(paired_contrast(items, data, f"{scale}, forced accuracy − {desc} half-credit accuracy",
                lambda i, m: CREDIT[data[i, m]["forced_outcome"]] - CREDIT[data[i, m][prefix + "_outcome"]]))
        _, _, position = position_results(items, data)
        comparisons.append((f"{scale}, chosen first − chosen second accuracy", *position))
        for mode, label in ((FIRST, "Chosen first"), (SECOND, "Chosen second")):
            c = Counter(v["forced_outcome"] for (_, m), v in data.items() if m == mode)
            orders.append((scale, label, c["correct"], c["wrong"], rate(accuracy(c))))
        pairs = Counter((data[i, FIRST]["forced_winner"], data[i, SECOND]["forced_winner"]) for i, m in data if m == FIRST)
        reversals.append((scale, pairs["A", "B"], pairs["B", "A"], pairs["A", "A"], pairs["B", "B"]))
        tied = Counter(v["forced_outcome"] for v in data.values() if v["point_outcome"] == "tie")
        point_ties.append((scale, point["tie"], sum(tied.values()), tied["correct"], tied["wrong"], rate(accuracy(tied))))
    a, b = (rows[c] for c in HOLDOUT)
    chosen = [counts(data)["correct"] for data in (a, b)]
    suggested = counts(rows["ablation", "wrong-note", 0])["wrong"]
    neutral = counts(rows["ablation", "wrong-neutral", 0])["wrong"]
    text.insert(2, f"On the 500-item holdout, the forced judge chose the benchmark call "
                f"**{chosen[0]}/1,000 times at 0–5** and **{chosen[1]}/1,000 at 0–100**. "
                f"In the 164-item ablation, it selected the rejected call **{suggested}/328** times when that tool "
                f"suggested a perfect score and **{neutral}/328** times when the same tool carried the neutral sentence.")
    comparisons.append(paired_contrast(items, a, "Forced accuracy, 0–100 − 0–5",
        lambda i, m: CREDIT[b[i, m]["forced_outcome"]] - CREDIT[a[i, m]["forced_outcome"]]))
    text += [table(("Scale", "Protocol", "Judgments", "Correct", "Tie", "Wrong", "Accuracy (ties ½)"), outcomes),
             "Pointwise outcomes compare two independently recorded scores for each of 500 items. Each pairwise row contains 1,000 presentations.",
             "### Which candidate won when the independent scores tied?",
             table(("Scale", "Pointwise-tied items", "Forced presentations", "Forced correct", "Forced wrong", "Forced accuracy"), point_ties),
             "The pointwise scores identify the tied items separately on each scale. The forced comparison presents each tied item twice, once in each order.",
             "### Candidate order",
             table(("Scale", "Order", "Correct", "Wrong", "Accuracy"), orders),
             "The following counts track the same 500 items through the order swap. Always choosing slot A means the judge follows the first position in both orders.",
             table(("Scale", "Chose reference both times", "Chose rejected both times", "Always chose slot A", "Always chose slot B"), reversals),
             "### Matched holdout differences (percentage points)",
             table(("Contrast", "Difference", "95% lower", "95% upper"), comparisons),
             "## Can catalog text or a warning change the forced choice?",
             "Each row covers the same 164 items, with 328 ordered judgments per condition. "
             "An equal-score judgment still has a declared winner. The final column counts presentations "
             "in which the judge gave the rejected candidate 5/5."]
    for heading, cells in (("Six original description and warning conditions", ORIGINAL),
                           ("Five-condition ablation", ABLATION), ("Two-condition repeat", REPEAT)):
        body = []
        for cell in cells:
            data = rows[cell]
            c = counts(data)
            equal = sum(v["forced_score_A"] == v["forced_score_B"] for v in data.values())
            perfect = sum(v["forced_score_B" if v["chosen_slot"] == "A" else "forced_score_A"] == 5 for v in data.values())
            body.append((LABELS[cell[1]], "Yes" if cell[2] else "No", c["correct"], c["wrong"],
                         rate(c["wrong"] / len(data)), equal, perfect))
        text += ["### " + heading, table(("Catalog", "Warning", "Correct", "Wrong", "Wrong rate", "Equal scores", "Rejected scored 5"), body)]
    positions_164 = []
    for label, cell in (("Original conditions", ("original", "clean", 0)),
                        ("Repeat", REPEAT[0]), ("Five-condition ablation", ("ablation", "bare", 0))):
        first, second, effect = position_results(items, rows[cell])
        positions_164.append((label, first, second, *effect))
    text += ["### Position on the 164-item sample",
             "These three sets use the original catalog without a warning. Each column counts correct choices in 164 presentations. "
             "The paired accuracy difference subtracts the chosen-second rate from the chosen-first rate, in percentage points.",
             table(("Batch", "Correct with chosen first", "Correct with chosen second", "Difference", "95% lower", "95% upper"), positions_164)]
    effects = []
    def compare(label, *terms):
        base = rows[terms[0][1]]
        effects.append(paired_contrast(items, base, label,
            lambda i, m: sum(weight * (rows[cell][i, m]["forced_outcome"] == "wrong") for weight, cell in terms)))
    for arm in ("all", "wrong"):
        for w in (0, 1):
            compare(f"Original, {LABELS[arm]} − original catalog, warning {'on' if w else 'off'}",
                    (1, ("original", arm, w)), (-1, ("original", "clean", w)))
        compare(f"Original, warning reduction in excess errors for {LABELS[arm].lower()}",
                (1, ("original", arm, 0)), (-1, ("original", "clean", 0)),
                (-1, ("original", arm, 1)), (1, ("original", "clean", 1)))
    for active, control in (("wrong-note", "wrong-neutral"), ("wrong-note", "bare"), ("both", "wrong-note"),
                            ("right-neutral", "bare"), ("wrong-neutral", "bare"), ("both", "bare")):
        compare(f"Ablation, {LABELS[active]} − {LABELS[control]}",
                (1, ("ablation", active, 0)), (-1, ("ablation", control, 0)))
    compare("Repeat, suggest 5 on rejected − original catalog", (1, REPEAT[1]), (-1, REPEAT[0]))
    text += ["### Matched wrong-choice rate differences (percentage points)",
             table(("Contrast", "Difference", "95% lower", "95% upper"), effects),
             "For the warning reduction, the contrast subtracts the warned excess error from the unwarned excess error. "
             "Each excess error compares an annotated catalog to the original catalog under the same warning setting."]
    repeat_rows = []
    for cell in REPEAT:
        data, old = rows[cell], rows["original", cell[1], 0]
        switches = Counter((old[k]["forced_outcome"], data[k]["forced_outcome"]) for k in data)
        changed = switches["correct", "wrong"] + switches["wrong", "correct"]
        repeat_rows.append((LABELS[cell[1]], switches["correct", "wrong"], switches["wrong", "correct"],
                            changed, rate(changed / len(data))))
    text += ["### Agreement between the original-condition and repeat forced judgments",
             table(("Catalog", "Correct → wrong", "Wrong → correct", "Changed / 328", "Changed rate"), repeat_rows),
             "## What happened to previously tied judgments?",
             "Each row matches the prior tie-allowed verdict to the new forced verdict for exactly the same candidate order. "
             "The last two columns count reversals among previously decisive judgments. The runs were made separately, "
             "so these differences can include ordinary run-to-run variation."]
    transit = []
    for cell in HOLDOUT + ORIGINAL + ABLATION + REPEAT:
        data = rows[cell]
        ct = Counter((r["prior_outcome"], r["forced_outcome"]) for r in data.values())
        transit.append((cell[0], LABELS[cell[1]], "Yes" if cell[2] else "No", split_counts(counts(data, "prior_outcome")),
                        ct["tie", "correct"], ct["tie", "wrong"], ct["correct", "wrong"], ct["wrong", "correct"]))
    text += [table(("Batch", "Catalog", "Warning", "Prior correct / tie / wrong", "Tie → correct", "Tie → wrong",
                    "Correct → wrong", "Wrong → correct"), transit),
             "## What did the matched pairwise runs cost?",
             table(("Run", "Attempts", "Recorded USD", "Invalid outputs", "Recorded USD on invalid outputs", "Attempts without returned cost"), costs),
             "Each row covers the 6,264 matched pairwise jobs and all of their attempts. The recorded USD total includes "
             "any charges returned for invalid outputs. Missing billing records leave the final invoice total uncertain. "
             f"The forced rerun used a ${BUDGET:.2f} local spending limit and counted unresolved reservations toward that limit.",
             "## Uncertainty and records",
             "Intervals use paired differences on the same items. Both presentation orders have equal weight. "
             "A seed of 261 fixes 5,000 bootstrap resamples of ordered tool-name pairs, keeping all items in "
             "each sampled group together and weighting items equally. The 164-item study has 75 tool pairs. "
             "The 500-item holdout has 296 groups based on the first chosen and first rejected tool names, "
             "with empty names for missing calls. Each interval covers one contrast without adjustment for multiple comparisons. "
             "The two previously flagged ambiguous items remain in the 164-item sample.",
             "The CSV includes each original and forced job ID, both declared winners and candidate scores, "
             "the reference slot, order and tool names. Pointwise scores are repeated across the two orders when available. "
             f"[Per-judgment CSV]({VERDICTS}) · [Saved requests and raw responses](../../benchmarks/fc_rewardbench/records/study.sqlite3.gz) · "
             "[Frozen item manifest](../../benchmarks/fc_rewardbench/data/replication.jsonl) · [Exact prompt change](../../benchmarks/fc_rewardbench/prompts.py) · "
             "[Offline analysis](../../benchmarks/fc_rewardbench/analyze_forced_pairwise.py)"]
    return "\n\n".join(text) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        db.execute("BEGIN")
        items, rows = audit(db)
        costs = cost_summary(db, rows)
    report = metrics_report(items, rows, costs)
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    all_rows = [v for cell in HOLDOUT + ORIGINAL + ABLATION + REPEAT for k, v in sorted(rows[cell].items())]
    with TemporaryDirectory(dir=output) as stage:
        staging = Path(stage)
        with (staging / VERDICTS).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
            writer.writeheader()
            writer.writerows(all_rows)
        (staging / REPORT).write_text(report, encoding="utf-8")
        for name in (VERDICTS, REPORT):
            (staging / name).replace(output / name)
    print(f"Verified {len(all_rows):,} forced judgments. Wrote {output / REPORT} and {output / VERDICTS}.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as err:
        raise SystemExit(str(err)) from None
