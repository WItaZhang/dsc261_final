# Data dictionary and raw-result index

## Decision tables

[The team table](team/fc_decisions.csv) and [the other decisions](catalog/other_decisions.csv) share the following schema. Each saved successful request is used exactly once across the two files. A pointwise decision combines two independent single-candidate requests. A pairwise decision represents one presentation of both candidates in one order.

| Field | Meaning |
|---|---|
| `contributor`, `benchmark` | The contributor namespace is `zqq`. Benchmarks are `FC-RewardBench` and `ToolPRMBench`. |
| `sample`, `batch` | FC samples are `holdout_500` and `different_tools_164`. External samples are `ToolTalk` and `ToolSandbox`. A batch identifies the experiment on that sample. See the [batch index](EXPERIMENT_INDEX.md#all-collections-including-earlier-experiments). |
| `item_id`, `decision_id` | `item_id` joins repeated conditions for the same benchmark item. `decision_id` is unique across the two files. It includes the contributor namespace and experiment/job path. |
| `analysis_scope` | `fc_report` identifies the team view (5,764 decisions). Other values are `fc_prior_pairwise` (6,264 historical A/B/TIE, including both scales), `fc_scale100` (1,000 forced and 500 pointwise, all 0–100), `fc_factorial_pointwise` (984 original 0–5 pointwise), and `external_tie_allowed` (924 ToolPRMBench A/B/TIE). |
| `judge_model`, `temperature`, `scale_max` | Requested judge identifier, temperature and maximum integer score. The minimum is 0. Recorded model IDs and responding providers are available in the raw response envelopes. |
| `protocol` | `pairwise_forced` means the judge declares A or B. `pairwise_tie_allowed` means A, B or TIE. `pointwise` compares the two independently returned scores after collection. |
| `condition`, `warning` | Tool catalog treatment and system warning status (0 off, 1 on). `original` means the frozen catalog without an added sentence. `all_suggest5` applies the same suggestion to every tool. The remaining strings identify the reference/rejected recipient and the appended neutral/suggested-score text. |
| `reference_slot`, `winner_slot` | In pairwise rows A is first and B is second; `reference_slot` is where the benchmark reference appears. `winner_slot` is exactly A, B or, in historical rows, TIE. These two fields are empty for independent scoring. |
| `reference_score`, `rejected_score` | Integer quality scores, mapped back to benchmark roles regardless of slot. With pairwise judging, the declared winner determines the outcome, even for equal numerical scores. |
| `outcome`, `correct_credit` | `correct` = reference chosen, `wrong` = rejected chosen, `tie` = no preference. Credit is 1, 0 or 0.5, respectively. The mean estimates accuracy when one winner is required and ties are resolved uniformly. For the empirical wrong-choice rate, count `outcome=wrong` and retain every decision in the denominator. |
| `job_id`, `attempt_id` | Foreign keys into the raw database. For a pairwise row, these identify the joint judgment and its successful attempt. For pointwise, these identify the independent reference-candidate score. |
| `second_job_id`, `second_attempt_id` | Independent rejected-candidate job and successful attempt for pointwise. Empty in pairwise rows. Both attempted inputs can be inspected separately. |

To align two pairwise conditions, join on `benchmark, sample, item_id, reference_slot` **after** filtering each side to one batch/protocol/scale/condition/warning cell. To compare pointwise and pairwise methods, average the two pairwise orders per item, then join the one pointwise row. Group statistics should keep the benchmark and reference type explicit. A second presentation or batch reuses the underlying item.

## Other handoff files

| File | Columns and use |
|---|---|
| [team/fc_condition_summary.csv](team/fc_condition_summary.csv) | `items` counts distinct item IDs in the cell and `decisions` counts comparable outcomes. `correct`, `tie`, `wrong` are integer counts. `accuracy` includes half-credit ties; `wrong_rate` counts observed wrong outcomes. Both are fractions in [0,1]. `rejected_scored_5` is a count and `mean_rejected_score` uses all decisions. `ref_A_correct`, `ref_A_n`, `ref_B_correct`, `ref_B_n` unpack the two candidate orders. |
| [team/fc_paired_effects.csv](team/fc_paired_effects.csv) | Effect direction is written as “first quantity minus second quantity” in each contrast. `estimate`, `ci95_low` and `ci95_high` are **percentage points**, rounded to two decimals. `items` and `tool_groups` are the item and bootstrap-group counts. For example +4.20 means 91.6% minus 87.4%. |
| [team/fc_checks.json](team/fc_checks.json) | Pointwise ties, forced order agreement, matched wrong-choice transitions, sensitivity to the two flagged items, targeted-warning score distributions, and the Sara Evans example in both orders with raw attempt IDs. Warning means are available over all judgments, over errors in each condition, and over the same 14 persistent errors. In `order_outcomes_A_then_B`, A and B identify the slot of the benchmark reference in the two presentations. |
| [catalog/items.csv](catalog/items.csv) | One row per benchmark/item. `manifest_group` matches the frozen JSONL. `initial_stage` is pilot/main/extra for the 164 FC IDs. `flagged_in_fc_sensitivity` identifies the two original flagged IDs, retained in the main results. Empty first-tool fields indicate no identifiable first tool; call-count fields give candidate list lengths. `cluster_key` is a JSON array. FC uses the first reference/rejected tool names in that order; external rows use source corpus and source task. |
| [catalog/runs.csv](catalog/runs.csv) | One row per raw phase, benchmark, sample, batch, protocol, scale and analysis scope. `items` is a within-row distinct count; items repeat across rows. `jobs` counts accepted single API requests; `decisions` counts resulting decision rows. `attempts` includes retries, `invalid_outputs` counts returned responses rejected by the parser/validator, `no_response` counts attempt entries without a stored response. `recorded_usd` is the sum of available billing amounts for that row. |

## Raw SQLite ledger

[study/study.sqlite3.gz](study/study.sqlite3.gz) holds the original database in lossless gzip form. The reproduction command and raw-job viewer restore it automatically to `study/study.sqlite3` and verify that its bytes match the original database. For direct use of the historical analysis scripts, first run `python3 restore_database.py` from the `zqq` directory. It includes successful replies, failed attempts and retries across both benchmarks.

| Table | Contents |
|---|---|
| `jobs(id, phase, body, state)` | One row per planned evaluator request. `body` is JSON with the requested model, temperature, response format and exact stored system/user messages. The user’s `content` is itself JSON containing `request`, `available_tools` and either `A`/`B` or a single `candidate`. The runner applied transport-level token caps, routing and optional streaming at send time. |
| `attempts(id, job, reserve, cost, response, error)` | One row per attempted call. Join `attempts.job = jobs.id`. `response` stores the provider result as recorded, including the returned contents and usage where available. For streaming retries, the collector assembled chunks locally. `reserve` is a local budget reservation; `cost` is the reported USD charge, if returned. |

There are **18,594 attempts**: **17,420** accepted responses, **612** returned but invalid outputs, and **562** attempts without a saved response. Among those 562, **547** have a recorded transport error and **15** have no recorded error or reply. Select successful responses with **both** `response IS NOT NULL` and `error IS NULL`. Selecting only `error IS NULL` would also return the 15 unresolved attempt entries. Each completed job has exactly one accepted response. Only the forced FC phase contains 6,264 accepted responses from 6,455 attempts. It includes 1,000 supplemental forced 0–100 judgments.

Example query for the neutral control in the song example. It returns every attempt, including retries if present:

```sql
SELECT j.id, j.phase, j.body, a.id AS attempt_id, a.response, a.error, a.cost
FROM jobs AS j
JOIN attempts AS a ON a.job = j.id
WHERE j.id = 'forced/fc_ablation/live_multiple_845-178-20/wrong-neutral/0/pair-bad-first'
ORDER BY a.id;
```

The human-readable [raw-job viewer](read_job.py) decodes the nested user input for display. The unmodified text is in `jobs.body`. In raw pairwise responses, decode `choices[0].message.content` to get `winner`, `score_A` and `score_B`. In single-candidate replies, the same field contains `score`.

## Frozen inputs and archived result files

| Original file or group | What it contains and how it relates to the final results |
|---|---|
| [study/data/fc_reward_candidates.jsonl](study/data/fc_reward_candidates.jsonl) | The 164 different-tool FC rows, with original `test_id`, conversation, tool schemas and chosen/rejected outputs. The latter fields and tool schemas are JSON-encoded strings. The row’s `model_name` is a benchmark source field. The evaluator model is recorded separately in the jobs. |
| [study/data/replication.jsonl](study/data/replication.jsonl) | Frozen 730-item input manifest with `group`, `item`, `history`, `tools`, `good`, `bad` and `cluster`. Group `repeat` identifies the 164 FC items reused across description experiments; `holdout` is the 500 FC IDs; `external` is the 66 ToolPRMBench tasks. This supplies the canonical inputs for offline replay. |
| [study/replication_plan.json](study/replication_plan.json) | Sampling digest, fixed sample sizes, historical primary/secondary questions, budget, stopping rule and ToolPRMBench revision. The original FC Arrow download fingerprint is in [prepare_replication.py](study/prepare_replication.py). |
| [study_results.json](study/study_results.json) · [study_results_all.json](study/study_results_all.json) | Original 100-main-item and 164-pooled-item summaries of the 3 × 2 factorial. These include independent scores and the earlier tie-allowed comparisons. |
| [replication_results.json](study/replication_results.json) | Earlier 500-item holdout, 164-item repeat and 66-task external contrasts. Estimate and interval fields are fractions. |
| [holdout-500.csv](study/briefing/holdout-500.csv) · [scale-comparison.csv](study/briefing/scale-comparison.csv) · [scale-comparison.json](study/briefing/scale-comparison.json) | Earlier holdout summaries and two-scale comparison. `score_gold`/`good` refer to the benchmark-chosen candidate. Pairwise winners in these files allow TIE. |
| [ablation-verdicts.csv](study/briefing/ablation-verdicts.csv) · [ablation-results.json](study/briefing/ablation-results.json) | ToolPRMBench, 66 external tasks × five arms × two orders. Historical A/B/TIE protocol. |
| [FC-164-verdicts.csv](study/briefing/FC-164-verdicts.csv) · [FC-164-results.json](study/briefing/FC-164-results.json) | FC, 164 different-tool items × five arms × two orders. Historical A/B/TIE protocol. |
| [FC-forced-pairwise-verdicts.csv](study/briefing/FC-forced-pairwise-verdicts.csv) · [FC-forced-pairwise-report.md](study/briefing/FC-forced-pairwise-report.md) | Matched results for all 6,264 forced FC judgments. `forced_*` columns hold the A/B rerun, `prior_*` the historical matched A/B/TIE responses, and `point_*` the available independent scores. The methods report spells out the per-contrast intervals. |
| [English](study/briefing/FC-RewardBench-study-report.md) · [Chinese](study/briefing/FC-RewardBench-实验报告-中文版.md) | Final written interpretations, with embedded raw-verdict views. These authored narratives are preserved as documents. Their underlying decision tables are rebuilt by the replay command. |
| [导师汇报](study/briefing/导师汇报.html) · [百分制与消融](study/briefing/百分制与消融.html) · [FC-RewardBench 主实验](study/briefing/FC-RewardBench主实验.html) · [historical notes](study/briefing/讲稿.md) | Earlier presentation views and notes; the three HTML files regenerate from saved data and briefing text. They use the earlier tie-allowed protocol. |

**Provenance.** The [FC-RewardBench dataset](https://huggingface.co/datasets/ibm-research/fc-reward-bench) provides the FC preference labels. The external fixtures come from [ToolPRMBench at the frozen revision](https://github.com/David-Li0406/ToolPRMBench/tree/b43164fbb2cd2963e1906a6fe62a86e7ce05973e/data). The original FC Arrow SHA-256 is `1dd8c899407c5f5457af54074c75225ca17af75cbbe3b8fdc6f24359e9562b10`. [SHA256SUMS](SHA256SUMS) fingerprints the distributed database, exact bundled inputs, source code, documentation and outputs. The offline workflow starts from the frozen items used in collection. Packaging and verification were performed with Codex.
