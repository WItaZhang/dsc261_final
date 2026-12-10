# FC-RewardBench

Reanalyze saved DeepSeek judgments of benchmark-preferred and rejected tool calls. The package covers 500 held-out items for protocol/order comparisons and a disjoint 164-item description-intervention sample. It evaluates stored candidate calls; it does not execute tools.

## Run

From the repository root, after following the root setup instructions:

```sh
python reproduce.py --benchmark fc_rewardbench
```

The benchmark also has a standard-library-only entry point (Python 3.9 or later):

```sh
python benchmarks/fc_rewardbench/reproduce.py --output reproduced/fc_rewardbench
```

Use a new or empty output directory. The command requires no API key, network access, or third-party packages. It restores the compressed ledger into a temporary directory, checks its original SHA-256, rebuilds the analyses, and compares the generated files with the references in [`results/fc_rewardbench`](../../results/fc_rewardbench). It exits with a nonzero status on a failed check. The source data and submitted reference results are never overwritten.

## Files

| Location | Contents |
|---|---|
| `data/` | Frozen candidates, sample manifest, original sampling plan, and provenance. |
| `records/study.sqlite3.gz` | Exact archived requests, responses, retries, and provider envelopes. |
| `build_tables.py` | Maps successful responses to candidate identity, constructs decision tables, and computes six paired effects and diagnostics. |
| `analyze_forced_pairwise.py` | Audits all 6,264 forced verdicts and rebuilds the detailed protocol/scale report. |
| `prompts.py` | Exact archived prompt constants, imported without collection/network code. |
| `read_job.py` | Displays one archived request and its attempts without modifying the source tree. |
| [`EXPERIMENT_INDEX.md`](EXPERIMENT_INDEX.md) | Conditions, contrasts, and links to final outputs. |
| [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) | Decision-table fields, denominators, and raw-ledger schema. |

To inspect the worked example from the paper, run from the repository root:

```sh
python benchmarks/fc_rewardbench/read_job.py forced/fc_ablation/live_multiple_845-178-20/wrong-note/0/pair-bad-first
```

## Outputs and checks

Generated files have the same names as the submitted references:

- `decisions.csv`: 5,764 main-analysis decisions on 664 FC items.
- `condition_summary.csv`: 15 protocol/condition/warning cells.
- `paired_effects.csv`: six matched contrasts with 95% confidence intervals.
- `diagnostics.json`: tie decomposition, order outcomes, warning transitions, and example IDs.
- `paired_verdicts.csv` and `analysis.md`: all 6,264 forced verdicts, their matched earlier decisions, and the detailed analysis.
- `protocol_controls.csv`: 8,748 earlier or alternate-scale FC decisions; it excludes external ToolPRMBench results.
- `items.csv` and `run_inventory.csv`: item metadata and run/attempt counts.
- `reproduction.json`: machine-readable check results; this is generated during validation.

The checks include byte-for-byte comparison of all nine reference files and explicit checks of pointwise accuracy (84.7%), forced pairwise accuracy (89.5%), reference-position counts (458/500 vs. 437/500), cue errors (14 vs. 25 out of 328), warning errors (19 vs. 19), rejected perfect scores (11 vs. 4), and both-order outcomes (431 correct and 36 wrong).

## Scope and provenance

The judge identifier was `deepseek/deepseek-v4.1-flash-1017`, at temperature 0. Pairwise accuracy follows the declared winner even when its numerical scores tie. Independent pointwise ties receive half credit. The paired intervals preserve the original 5,000-draw bootstrap, seed 261, grouping items by their ordered first-tool pair and keeping the two presentation orders together.

Inputs and the compressed ledger are byte-identical to the source snapshot recorded in [`data/provenance.json`](data/provenance.json). The ledger and original frozen manifest also retain 66 external ToolPRMBench tasks to preserve the collection record, but this entry point exports only FC analyses. Full online collection scripts, earlier HTML presentation views, duplicate narrative reports, and external-only exports remain available in the [original source snapshot](https://github.com/WItaZhang/dsc261_final/tree/5016f2bf98d23868cf946f5b2fae7a72c9a51a84/zqq).

Pointwise and forced pairwise judgments came from separate runs. The intervention sample requires different tools and one identifiable call per candidate. Results are restricted to these samples and fixed English interventions; replaying archived judgments does not establish that a fresh hosted-model run will return the same outputs.
