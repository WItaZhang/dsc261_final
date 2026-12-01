# ZQQ · Tool-call judging experiments

This is the FC-RewardBench contribution to the DSC 261 group project. The judge compared stored candidate tool calls against the benchmark preference. The final group analysis uses a 0–5 scale and forced A/B pairwise decisions. A separate pointwise baseline scores each candidate independently. All earlier runs and all saved API attempts are included.

**给组员：** 合并逐题结果用 [team/fc_decisions.csv](team/fc_decisions.csv)。找“这是哪个实验、哪组和哪组比”用 [实验索引](EXPERIMENT_INDEX.md)。要复算，进入 `zqq` 后运行 `python3 reproduce.py`，无需 API key。一次 pointwise 判断由两条独立回复组成，表中已经合成一行。

## Choose a starting file

| What do you need? | Open this | Unit |
|---|---|---|
| Rows to merge with the other contributors | [FC report decisions](team/fc_decisions.csv) | 5,764 decisions on 664 distinct benchmark IDs. One ordered pairwise presentation or one pair of independent scores per row. |
| Accuracy, ties, wrong choices and rejected perfect scores | [FC condition summary](team/fc_condition_summary.csv) | 15 rows, one per batch × protocol × condition × warning setting. |
| Effect sizes and 95% intervals | [Paired effects](team/fc_paired_effects.csv) | Six matched contrasts, in percentage points. |
| Tie breakdown, individual reversals and the worked song example | [Diagnostic counts and raw job IDs](team/fc_checks.json) | Counts matched within the same item and presentation order. |
| Which experiment produced a row? | [Experiment index](EXPERIMENT_INDEX.md) and [run inventory](catalog/runs.csv) | Questions, controls, raw phases, sample sizes and request counts. |
| What do the columns mean? | [Data dictionary](DATA_DICTIONARY.md) and [item index](catalog/items.csv) | Field definitions and one row for each of 730 benchmark items across both datasets. |
| Historical, alternate-scale or external runs | [Other decisions](catalog/other_decisions.csv) | 9,672 additional decisions with the same column names as the team file. The two files have disjoint decision IDs. |
| Original requests, responses, retries and billing fields | [Raw SQLite ledger](study/study.sqlite3.gz) | 17,420 completed jobs and 18,594 attempts. Use `read_job.py` to inspect a job. |
| Full written interpretation | [English study report](study/briefing/FC-RewardBench-study-report.md) · [中文实验报告](study/briefing/FC-RewardBench-实验报告-中文版.md) | Detailed FC results and limitations, including the supplemental scale comparison. |

## Reproduce the results

After cloning or downloading the repository, run the following from a terminal. Use Python 3.9 or later on macOS or Linux; Windows users can use WSL. The offline workflow uses only the Python standard library. The saved inputs and model responses are inside this folder.

```sh
cd zqq
python3 reproduce.py
```

The raw ledger is stored as `study/study.sqlite3.gz` (29.3 MB) to fit GitHub’s file limit. The reproduction command and raw-job viewer automatically restore `study/study.sqlite3` and verify its original SHA-256 before reading it.

The command verifies the release checksums, rebuilds the seven handoff files under `team/` and `catalog/`, reconstructs the saved request templates across all eight raw job phases, and regenerates 15 archived analysis outputs. It compares the rebuilt files byte for byte. On success it prints **PASS**. It writes its working copy in the system temporary directory. To keep the regenerated tables and reports, use a new or empty destination:

```sh
python3 reproduce.py --output ../zqq-reproduced
```

For one concrete trace, this command displays the user request, tool catalog, both candidates, system rubric and recorded attempts for the playback call with the score suggestion:

```sh
python3 read_job.py forced/fc_ablation/live_multiple_845-178-20/wrong-note/0/pair-bad-first
```

The saved response for that presentation gives **A = 3, B = 2, winner A**. The benchmark reference is in slot B. Substitute `wrong-neutral` for `wrong-note` to see the matched control. Its scores are **A = 1, B = 5, winner B**. The [data dictionary](DATA_DICTIONARY.md#raw-sqlite-ledger) gives the equivalent database query.

## Merge with the group analysis

1. Import [the team decision table](team/fc_decisions.csv). Keep `decision_id` as the row key and `benchmark` + `item_id` as the item key. Join [item metadata](catalog/items.csv) on the item key if you need tool groups.
2. Select the batch, condition, warning and protocol for the question. For baseline accuracy use `batch=holdout`, `condition=original`, `warning=0`; group by `protocol`. The 500 independent score pairs and 1,000 ordered A/B decisions both refer to the same 500 items. Take the mean of `correct_credit` within each protocol.
3. For the score-injection comparison use `batch=ablation` and pair the `rejected_neutral` and `rejected_suggest5` rows on item and reference slot. For the warning use `batch=factorial`, `condition=rejected_suggest5` and pair warning 0 with 1. The same 164 IDs also recur in the repeat batch.
4. Keep each task’s target and denominator when reporting group results. In FC, “correct” means selecting the benchmark-preferred call. Source CSVs in `study/briefing/` and the condition summary are alternate views of decisions already represented in the tables.

The collection code and original inputs live in [study/](study/). The [code index and live recollection instructions](EXPERIMENT_INDEX.md#code-and-recollection) describe the original runner. New API calls can produce different decisions. The group can reproduce every packaged analysis table from the recorded run without buying credits.
