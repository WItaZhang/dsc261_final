# FC-RewardBench data dictionary

## Decision tables

[`decisions.csv`](../../results/fc_rewardbench/decisions.csv) and [`protocol_controls.csv`](../../results/fc_rewardbench/protocol_controls.csv) use the same schema. One pointwise row combines two independent requests; one pairwise row represents one candidate order. The main table has 5,764 rows. The control table has 8,748 earlier or alternate-scale FC rows. They are different views of decisions, not additional benchmark items.

| Fields | Meaning |
|---|---|
| `contributor`, `benchmark` | Stable namespace `fc_rewardbench` and benchmark name `FC-RewardBench`. The inherited `contributor` field is now keyed by benchmark rather than a person. |
| `sample`, `batch` | Samples are `holdout_500` and `different_tools_164`. Batches are `holdout`, `factorial`, `repeat`, and `ablation`. |
| `item_id`, `decision_id` | Item key and unique decision key. Repeated orders and conditions share the item key. The namespace was changed from `zqq/` to `fc_rewardbench/`; original raw job IDs were preserved. |
| `analysis_scope` | `fc_report`: main 0–5 view. Controls: `fc_prior_pairwise` (6,264 earlier tie-allowed decisions), `fc_scale100` (1,500 forced or pointwise decisions), and `fc_factorial_pointwise` (984 independent score pairs). |
| `judge_model`, `temperature`, `scale_max` | Requested judge identifier, sampling temperature, and maximum integer score. |
| `protocol` | `pointwise`, `pairwise_forced`, or `pairwise_tie_allowed`. |
| `condition`, `warning` | Catalog treatment and system warning off/on (0/1). See [experiment index](EXPERIMENT_INDEX.md). |
| `reference_slot`, `winner_slot` | Candidate identity mapped to displayed A/B slots. Empty for pointwise; TIE is possible only under the earlier pairwise protocol. |
| `reference_score`, `rejected_score` | Quality scores mapped to benchmark roles independently of candidate order. |
| `outcome`, `correct_credit` | `correct`, `wrong`, or `tie`, with credit 1, 0, or 0.5. Pointwise tie credit is the expected accuracy of uniform random tie-breaking. The pairwise winner determines correctness even when scores tie. |
| `job_id`, `attempt_id` | Raw ledger foreign keys for the accepted pairwise request, or reference-side independent request. |
| `second_job_id`, `second_attempt_id` | Rejected-side independent request and accepted attempt; empty for pairwise. |

Match conditions by `benchmark, sample, item_id, reference_slot` after filtering each side to one batch/protocol/scale/condition/warning cell. For pointwise vs. pairwise, first average the two pairwise orders within each item. Never count duplicate orders as independent benchmark items.

## Summary and audit outputs

| File | Contents |
|---|---|
| `condition_summary.csv` | 15 cells; counts of items, decisions, correct/tied/wrong outcomes, rejected perfect scores, and outcomes by reference slot. Accuracy and wrong rate are fractions in [0,1]. |
| `paired_effects.csv` | Six effects and 95% intervals, in percentage points. Each label defines active minus control. |
| `diagnostics.json` | Tie decomposition, both-order outcomes, matched flips, ambiguous-item sensitivity, warning quality-score distributions, and a worked example with job IDs. |
| `items.csv` | 664 FC items, their initial stage, tool names/counts, ambiguity flags, and ordered-tool cluster keys. |
| `run_inventory.csv` | FC run cells, successful jobs, comparable decisions, attempts, invalid outputs, missing replies, and recorded charges. Items may recur across cells. |
| `paired_verdicts.csv` | All 6,264 forced verdicts plus matched historical and independent scores. Pointwise scores repeat across the two ordered rows when available; do not sum them twice. |
| `analysis.md` | Detailed, deterministically regenerated analysis with the original statistical methods. |
| `reproduction.json` | Generated validation receipt. It is not an experimental result. |

## Raw ledger and frozen inputs

`records/study.sqlite3.gz` is the original lossless ledger. Both the reproduction command and raw-job viewer decompress it in a temporary directory and verify SHA-256 `9fcf0b5015e737f53e34da4f8d5d859debaddd705b96dc57b4374fab777e1cca`. No database is written into the benchmark source folder.

| SQLite table | Contents |
|---|---|
| `jobs(id, phase, body, state)` | Planned request; `body` has model, temperature, format, and the exact system/user messages. The user content is itself JSON with request, tools, and candidates. |
| `attempts(id, job, reserve, cost, response, error)` | Every recorded attempt and provider response envelope, including failed attempts, usage, and recorded charges. |

The unmodified ledger includes **17,420 accepted responses and 18,594 attempts** across FC and earlier external tasks. It has 612 invalid returned outputs and 562 entries without a response. Of the latter, 15 also lack an error field. Select accepted responses using **both `response IS NOT NULL` and `error IS NULL`**. The forced FC phase has 6,264 accepted responses from 6,455 attempts, including the 1,000 supplemental forced 0–100 judgments. The default exports filter out the external ToolPRMBench experiment.

`data/replication.jsonl` is the frozen 730-item manifest: 500 FC holdout, 164 FC description-study, and 66 external tasks. `data/fc_reward_candidates.jsonl` preserves the 164 candidate source rows, and `data/replication_plan.json` preserves the historical sampling plan. Provenance and original input checksums are recorded in [`data/provenance.json`](data/provenance.json). Keeping the full source ledger and manifest preserves their original bytes; it does not broaden the scope of the submitted FC results.
