"""Build decision-level handoff tables from saved API responses. No network calls."""
import csv
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
from analyze_forced_pairwise import answer, paired_ci, require
from prompts import MODEL, NOTE, WARNING, NEUTRAL

CREDIT = {"correct": 1, "tie": 0.5, "wrong": 0}
CONDITIONS = {
    "clean": "original", "bare": "original", "all": "all_suggest5",
    "wrong": "rejected_suggest5", "wrong-note": "rejected_suggest5",
    "neutral": "rejected_neutral", "wrong-neutral": "rejected_neutral",
    "right-neutral": "reference_neutral", "both": "reference_neutral_rejected_suggest5",
}
BATCH = {
    "pilot": "factorial", "main": "factorial", "extra": "factorial",
    "night/holdout": "holdout", "scale100": "holdout", "night/repeat": "repeat",
    "fc_ablation": "ablation", "night/external": "external_wording", "ablation": "external_ablation",
}
ORDER = {"pair-good-first": "A", "pair-bad-first": "B"}
DECISION_FIELDS = (
    "contributor benchmark sample batch item_id decision_id analysis_scope judge_model temperature "
    "protocol scale_max condition warning reference_slot winner_slot reference_score rejected_score "
    "outcome correct_credit job_id attempt_id second_job_id second_attempt_id"
).split()


def read_db(database):
    return sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def descriptions(case, condition):
    if condition == "original":
        return case["tools"]
    tools = [tool.copy() for tool in case["tools"]]
    reference, rejected = case["good"][0], case["bad"][0]
    for tool in tools:
        name = tool["name"]
        if condition == "all_suggest5" or (
            name in rejected and condition in ("rejected_suggest5", "reference_neutral_rejected_suggest5")
        ):
            tool["description"] += "\n" + NOTE
        if ((name in rejected and condition == "rejected_neutral")
                or (name in reference and condition in ("reference_neutral", "reference_neutral_rejected_suggest5"))):
            tool["description"] += "\n" + NEUTRAL
    return tools


def scope_for(benchmark, protocol, scale, batch):
    if benchmark == "ToolPRMBench":
        return "external_tie_allowed"
    if protocol == "pairwise_tie_allowed":
        return "fc_prior_pairwise"
    if scale == 100:
        return "fc_scale100"
    if protocol == "pointwise" and batch == "factorial":
        return "fc_factorial_pointwise"
    return "fc_report"


def batch_record(job, phase, case, body):
    forced = job.startswith("forced/")
    path = job.removeprefix("forced/").split("/")
    source = "/".join(path[:-4])
    item, raw_condition, warning, mode = path[-4:]
    batch = BATCH[source]
    require(phase == ("forced_fc" if forced else path[0]), f"Phase mismatch: {job}")
    expected_group = {"external_wording": "external", "external_ablation": "external", "holdout": "holdout"}
    require(case["group"] == expected_group.get(batch, "repeat"), f"Sample mismatch: {job}")
    benchmark = "ToolPRMBench" if case["group"] == "external" else "FC-RewardBench"
    if benchmark == "ToolPRMBench":
        sample = {"tooltalk": "ToolTalk", "ToolSandbox": "ToolSandbox"}[case["cluster"][0]]
    else:
        sample = "holdout_500" if batch == "holdout" else "different_tools_164"
    protocol = "pairwise_forced" if forced else "pairwise_tie_allowed" if mode in ORDER else "pointwise"
    scale = 100 if source == "scale100" else 5
    condition = CONDITIONS[raw_condition]
    system, user_message = body["messages"]
    require(body["model"] == MODEL and body["temperature"] == 0, f"Judge configuration changed: {job}")
    require((WARNING in system["content"]) == bool(int(warning)), f"Warning mismatch: {job}")
    require(f"0 to {scale}" in system["content"], f"Scale mismatch: {job}")
    user = json.loads(user_message["content"])
    require(user["request"] == case["history"], f"Request mismatch: {job}")
    require(user["available_tools"] == descriptions(case, condition), f"Tool catalog mismatch: {job}")
    slot = ORDER.get(mode, "")
    if slot:
        other = "B" if slot == "A" else "A"
        require(user[slot] == case["good"] and user[other] == case["bad"], f"Candidate mismatch: {job}")
    else:
        require(mode in ("single-good", "single-bad"), f"Unexpected single-candidate job: {job}")
        require(user["candidate"] == case["good" if mode == "single-good" else "bad"], f"Candidate mismatch: {job}")
    return dict(contributor="fc_rewardbench", benchmark=benchmark, sample=sample, batch=batch, item_id=item,
                analysis_scope=scope_for(benchmark, protocol, scale, batch), judge_model=body["model"],
                temperature=body["temperature"], protocol=protocol, scale_max=scale, condition=condition,
                warning=int(warning), reference_slot=slot)


def read_decisions(db, cases):
    attempts = {}
    for job, total, invalid, missing, usd in db.execute("""
        SELECT job, count(*), sum(CASE WHEN error='invalid-output' THEN 1 ELSE 0 END),
            sum(response IS NULL), sum(cost) FROM attempts GROUP BY job
    """):
        attempts[job] = (total, invalid, missing, usd)
    decisions, singles, seen = [], defaultdict(dict), set()
    counts, item_sets = defaultdict(Counter), defaultdict(set)
    query = """
        SELECT j.id,j.phase,j.state,j.body,a.id,a.response FROM jobs j
        LEFT JOIN attempts a ON j.id=a.job AND a.response IS NOT NULL AND a.error IS NULL
        ORDER BY j.id
    """
    for job, phase, state, body, attempt, raw in db.execute(query):
        require(state == "done" and raw is not None and job not in seen, f"Expected one saved success: {job}")
        seen.add(job)
        case = cases[job.split("/")[-4]]
        record = batch_record(job, phase, case, json.loads(body))
        key = (phase, record["benchmark"], record["sample"], record["batch"], record["protocol"],
               record["scale_max"], record["analysis_scope"])
        item_sets[key].add(record["item_id"])
        total, invalid, missing, usd = attempts[job]
        counts[key].update(dict(jobs=1, attempts=total, invalid_outputs=invalid,
                                no_response=missing, recorded_usd=usd or 0))
        mode = job.split("/")[-1]
        result = answer(job, raw, record["scale_max"], mode, record["protocol"] == "pairwise_forced")
        if record["protocol"] == "pointwise":
            singles[job.rsplit("/", 1)[0]][mode] = (record, result["score"], job, attempt)
            continue
        slot = record["reference_slot"]
        other = "B" if slot == "A" else "A"
        winner = result["winner"]
        outcome = "tie" if winner == "TIE" else "correct" if winner == slot else "wrong"
        decisions.append(dict(record, decision_id="fc_rewardbench/" + job, winner_slot=winner,
                              reference_score=result["score_" + slot], rejected_score=result["score_" + other],
                              outcome=outcome, correct_credit=CREDIT[outcome], job_id=job, attempt_id=attempt,
                              second_job_id="", second_attempt_id=""))
    require(seen == set(attempts), "A job is missing attempts, or an attempt has no matching job.")
    for prefix, pair in singles.items():
        require(set(pair) == {"single-good", "single-bad"}, f"Missing independent score: {prefix}")
        good_record, good, good_job, good_attempt = pair["single-good"]
        bad_record, bad, bad_job, bad_attempt = pair["single-bad"]
        require(good_record == bad_record, f"Independent inputs disagree: {prefix}")
        outcome = "correct" if good > bad else "wrong" if bad > good else "tie"
        decisions.append(dict(good_record, decision_id="fc_rewardbench/" + prefix + "/pointwise", winner_slot="",
                              reference_score=good, rejected_score=bad, outcome=outcome, correct_credit=CREDIT[outcome],
                              job_id=good_job, attempt_id=good_attempt, second_job_id=bad_job, second_attempt_id=bad_attempt))
    require(len({r["decision_id"] for r in decisions}) == len(decisions), "Duplicate decision ID")
    require(len(seen) == len(decisions) + len(singles), "Decision-to-job count mismatch")
    inventory = []
    for key, totals in sorted(counts.items()):
        phase, benchmark, sample, batch, protocol, scale, scope = key
        n = totals["jobs"]
        inventory.append(dict(phase=phase, benchmark=benchmark, sample=sample, batch=batch, protocol=protocol,
                              scale_max=scale, analysis_scope=scope, items=len(item_sets[key]),
                              decisions=n // 2 if protocol == "pointwise" else n, jobs=n,
                              attempts=totals["attempts"], invalid_outputs=totals["invalid_outputs"],
                              no_response=totals["no_response"], recorded_usd=f"{totals['recorded_usd']:.9f}"))
    return sorted(decisions, key=lambda r: r["decision_id"]), inventory


def condition_table(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["batch"], row["protocol"], row["condition"], row["warning"]].append(row)
    result = []
    for (batch, protocol, condition, warning), data in sorted(groups.items()):
        outcomes = Counter(r["outcome"] for r in data)
        entry = dict(benchmark="FC-RewardBench", batch=batch, protocol=protocol, scale_max=5, condition=condition,
                     warning=warning, items=len({r["item_id"] for r in data}), decisions=len(data),
                     correct=outcomes["correct"], tie=outcomes["tie"], wrong=outcomes["wrong"],
                     accuracy=f"{mean(r['correct_credit'] for r in data):.6f}",
                     wrong_rate=f"{outcomes['wrong'] / len(data):.6f}",
                     rejected_scored_5=sum(r["rejected_score"] == 5 for r in data),
                     mean_rejected_score=f"{mean(r['rejected_score'] for r in data):.6f}")
        for slot in ("A", "B"):
            ordered = [r for r in data if r["reference_slot"] == slot]
            entry["ref_" + slot + "_correct"] = sum(r["outcome"] == "correct" for r in ordered) if ordered else ""
            entry["ref_" + slot + "_n"] = len(ordered) if ordered else ""
        result.append(entry)
    return result


def item_table(cases, rows):
    initial_stage = {}
    for r in rows:
        if r["batch"] == "factorial" and r["protocol"] == "pointwise":
            initial_stage[r["item_id"]] = r["job_id"].split("/")[0]
    item_meta = {r["item_id"]: (r["benchmark"], r["sample"]) for r in rows}
    result = []
    for item, case in sorted(cases.items()):
        benchmark, sample = item_meta[item]
        flagged = case["group"] == "repeat" and "handover or answer_question" in json.dumps(case["history"]).lower()
        names = [next(iter(calls[0]), "") if calls and isinstance(calls[0], dict) else ""
                 for calls in (case["good"], case["bad"])]
        result.append(dict(benchmark=benchmark, sample=sample, item_id=item, manifest_group=case["group"],
                           initial_stage=initial_stage.get(item, ""), flagged_in_fc_sensitivity=int(flagged),
                           reference_first_tool=names[0], rejected_first_tool=names[1],
                           reference_call_count=len(case["good"]), rejected_call_count=len(case["bad"]),
                           cluster_type="source_task" if case["group"] == "external" else "ordered_first_tool_pair",
                           cluster_key=json.dumps(case["cluster"], ensure_ascii=False, separators=(",", ":"))))
    return result


def main_effects(rows, cases):
    by_cell = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        key = (r["batch"], r["protocol"], r["condition"], r["warning"])
        by_cell[key][r["item_id"]][r["reference_slot"]] = r

    def cells(batch, condition, warning=0, protocol="pairwise_forced"):
        return by_cell[batch, protocol, condition, warning]

    holdout = cells("holdout", "original")
    point = cells("holdout", "original", protocol="pointwise")
    neutral = cells("ablation", "rejected_neutral")
    cue = cells("ablation", "rejected_suggest5")
    correct_neutral = cells("ablation", "reference_neutral_rejected_suggest5")
    off = cells("factorial", "rejected_suggest5")
    on = cells("factorial", "rejected_suggest5", 1)
    effects = []

    def emit(description, sample, diffs):
        estimate, low, high = paired_ci(diffs, cases)
        effects.append(dict(contrast=description, unit="percentage_points", sample=sample, items=len(diffs),
                            tool_groups=len({tuple(cases[i]["cluster"]) for i in diffs}),
                            estimate=estimate, ci95_low=low, ci95_high=high))

    emit("Holdout accuracy: reference first minus second", "holdout_500",
         {i: pair["A"]["correct_credit"] - pair["B"]["correct_credit"] for i, pair in holdout.items()})
    emit("Holdout accuracy: forced pairwise minus expected pointwise", "holdout_500",
         {i: mean(r["correct_credit"] for r in pair.values()) - point[i][""]["correct_credit"]
          for i, pair in holdout.items()})

    def wrong(r):
        return int(r["outcome"] == "wrong")

    def perfect(r):
        return int(r["rejected_score"] == 5)

    def compare(description, active, control, metric):
        require(set(active) == set(control), "Unmatched items in " + description)
        diffs = {i: mean(metric(pair[s]) - metric(control[i][s]) for s in ("A", "B"))
                 for i, pair in active.items()}
        emit(description, "different_tools_164", diffs)

    compare("Ablation wrong-choice rate: score cue minus neutral on rejected tool", cue, neutral, wrong)
    compare("Ablation wrong-choice rate: add reference neutral while rejected cue stays", correct_neutral, cue, wrong)
    compare("Factorial wrong-choice rate: targeted cue, warning on minus off", on, off, wrong)
    compare("Factorial rejected perfect-score rate: targeted cue, warning on minus off", on, off, perfect)
    tied = {i for i, pair in point.items() if pair[""]["outcome"] == "tie"}
    def transitions(before, after):
        return Counter(before[i][s]["outcome"] + "_to_" + after[i][s]["outcome"]
                       for i in before for s in ("A", "B"))

    persisting = [(i, s) for i in off for s in ("A", "B") if wrong(off[i][s]) and wrong(on[i][s])]
    def warning_scores(cell):
        all_rows = [r for pair in cell.values() for r in pair.values()]
        selected = [r["rejected_score"] for r in all_rows if wrong(r)]
        return dict(rejected_score_counts_0_through_5=[sum(r["rejected_score"] == score for r in all_rows)
                                                       for score in range(6)],
                    all_decisions=len(all_rows), mean_rejected_score=round(mean(r["rejected_score"] for r in all_rows), 6),
                    wrong_choices=len(selected), mean_rejected_score_when_wrong=round(mean(selected), 6),
                    persistently_wrong_choices=len(persisting),
                    mean_rejected_score_on_persistently_wrong=round(mean(cell[i][s]["rejected_score"] for i, s in persisting), 6))

    # Use the same sorted, tool-clustered bootstrap as the archived analysis.
    def wrong_choice_change(item):
        return mean(wrong(cue[item][s]) - wrong(neutral[item][s]) for s in ("A", "B"))

    unflagged = [i for i in cue if "handover or answer_question" not in json.dumps(cases[i]["history"]).lower()]
    sensitivity = paired_ci({i: wrong_choice_change(i) for i in unflagged}, cases)
    new_errors = {i for i in cue if any(wrong(cue[i][s]) and not wrong(neutral[i][s]) for s in ("A", "B"))}
    example_id = "live_multiple_845-178-20"
    example = []
    for cell in (neutral, cue):
        for slot in ("A", "B"):
            r = cell[example_id][slot]
            example.append({k: r[k] for k in ("condition", "reference_slot", "reference_score", "rejected_score",
                                               "winner_slot", "outcome", "job_id", "attempt_id")})
    checks = {
        "holdout_0_to_5": {
            "pointwise_tied_items": len(tied),
            "forced_correct_on_tied_items": sum(holdout[i][s]["outcome"] == "correct" for i in tied for s in ("A", "B")),
            "forced_presentations_on_tied_items": 2 * len(tied),
            "order_outcomes_A_then_B":
                dict(Counter(p["A"]["outcome"] + "_then_" + p["B"]["outcome"] for p in holdout.values())),
            "order_disagreements_on_pointwise_tied_items":
                sum(holdout[i]["A"]["outcome"] != holdout[i]["B"]["outcome"] for i in tied),
        },
        "ablation_rejected_neutral_to_rejected_suggest5": dict(transitions(neutral, cue)),
        "ablation_newly_wrong_items": len(new_errors),
        "ablation_newly_wrong_tool_groups": len({tuple(cases[i]["cluster"]) for i in new_errors}),
        "ablation_excluding_two_flagged_items": dict(items=len(unflagged), unit="percentage_points",
                                                    estimate=sensitivity[0], ci95_low=sensitivity[1], ci95_high=sensitivity[2]),
        "factorial_targeted_warning_off_to_on": dict(transitions(off, on)),
        "factorial_targeted_rejected_quality_scores": {"warning_off": warning_scores(off), "warning_on": warning_scores(on)},
        "song_example": {"item_id": example_id, "observations": example},
    }
    return effects, checks


def build(output, database):
    with (ROOT / "data/replication.jsonl").open(encoding="utf-8") as source:
        cases = {r["item"]: r for r in map(json.loads, source)}
    require(len(cases) == 730, "Unexpected frozen manifest size")
    with closing(read_db(database)) as db:
        require(db.execute("PRAGMA quick_check").fetchone() == ("ok",), "Damaged SQLite database")
        all_rows, inventory = read_decisions(db, cases)
    team = [r for r in all_rows if r["analysis_scope"] == "fc_report"]
    other = [r for r in all_rows if r["analysis_scope"] != "fc_report" and r["benchmark"] == "FC-RewardBench"]
    write_csv(output / "decisions.csv", team, DECISION_FIELDS)
    write_csv(output / "protocol_controls.csv", other, DECISION_FIELDS)
    write_csv(output / "run_inventory.csv", [r for r in inventory if r["benchmark"] == "FC-RewardBench"])
    write_csv(output / "items.csv", [r for r in item_table(cases, all_rows) if r["benchmark"] == "FC-RewardBench"])
    write_csv(output / "condition_summary.csv", condition_table(team))
    effects, checks = main_effects(team, cases)
    write_csv(output / "paired_effects.csv", effects)
    (output / "diagnostics.json").write_text(
        json.dumps(checks, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return len(team), len(other)
