# Reproducibility guide

The unified runner is `python reproduce.py --benchmark all`. It verifies the
packaged files, checks the pinned analysis dependencies, confirms that the
offline guard is active, and invokes each benchmark's `reproduce.py`.

The default output parent is `reproduced/`. Use `--output PATH` for another run.
Existing nonempty benchmark outputs, logs, and run reports are preserved; the
runner asks for a new output path instead of overwriting them.

## Result-to-code map

Paths in the inputs column are relative to the indicated benchmark directory.
Outputs are written under `reproduced/<benchmark>/` unless another output parent
is selected. Submitted reference files live separately under `results/<benchmark>/`.

| Benchmark / paper finding | Stored inputs | Analysis code | Generated outputs |
|---|---|---|---|
| JudgeBench: prompt accuracy, subgroups, order effects and rerun variability | `data/*.jsonl`, `records/deepseek-flash/judgments.jsonl` | `benchmarks/judgebench/analyze.py` | `accuracy.csv`, `position.csv`, `prompt_effects.csv`, `noise_floor.csv`, `summary.md` |
| JudgeBench: consistent-only accuracy and errors in both orders | Same saved item/order records | `benchmarks/judgebench/analyze.py` | `consistent_only.csv`, `metrics.json` |
| LLMBar: protocol gains, Natural/Adversarial subsets, length, tokens and T=0.7 probe | Frozen `data/*/dataset.json`, `records/judgments.jsonl`, `records/judgments_t07.jsonl` | `benchmarks/llmbar/analyze.py` | `results.md`, `accuracy.csv`, `position.csv`, `flip_direction.csv`, `noise_floor.csv`, `prompt_effect.csv`, `t07_repeat.csv`, `length.csv` |
| MT-Bench: full/filtered agreement, ordering, length and authorship | `data/pairs.jsonl`, `data/reference_judgments.jsonl`, `records/raw_outputs.jsonl`, `records/raw_repeats.jsonl` | `benchmarks/mtbench/mtbench_judge.py` | `results_by_pair.csv`, `summary.json`, `analysis.log` |
| FC-RewardBench: protocol and scale comparison, ties, swaps, cues and warnings | `data/` manifests, `records/study.sqlite3.gz` | `benchmarks/fc_rewardbench/build_tables.py`, `analyze_forced_pairwise.py` | `condition_summary.csv`, `paired_effects.csv`, `diagnostics.json`, `analysis.md`, decision/control/verdict tables |
| EPITOME: agreement, invariance, prompt/translation changes, attacks and sensitivity | `data/pairs.csv`, `records/*.jsonl` | `benchmarks/epitome/epitome_analyze.py` | `consistency.csv`, `self_consistency.csv`, `robustness.csv`, `sensitivity.csv`, `report_tables.md` |
| EPITOME: confidence calibration and entropy-based instability detection | `records/calib_logprob_t1.jsonl` and matched condition records | `benchmarks/epitome/epitome_analyze.py` | `calibration.csv`, `uncertainty.csv` |

Every benchmark also writes `reproduction.json`, listing its checks and any
documented differences from the manuscript. The top-level report is
`reproduction-all.json` (or `reproduction-<benchmark>.json` for a single task).

## Environment and inputs

The reference environment is CPython 3.12 with `requirements.txt`. The file pins
all analysis dependencies and their hashes; `requirements.in` lists the six
direct dependencies. Package installation requires network access. Analysis
uses bundled inputs and saved responses; it does not contact GitHub, Hugging
Face, a model provider, or a local model server.

The LLMBar data snapshot is pinned to upstream commit
`900616bff90b6c6c8e1681f7d079250637c55992`. The MT-Bench reference metadata is
pinned to Hugging Face revision `f7d2896d2cc5d80f8b55c2bbc722613555233c25`.
Both provenance files record the source URLs, retained rows, and hashes. These
snapshots replace the original analysis-time downloads.

Original model identifiers, inference settings, and collection records are
retained under each benchmark's `records/`, `config/`, or raw ledger. Collection
helpers retained in some benchmark directories are historical source code;
the unified runner never invokes them. Full omitted collection scripts remain
available at the source commit in [provenance.md](provenance.md).

## Statistical conventions

- Candidate decisions are mapped back to identity before comparing orders.
- JudgeBench and LLMBar retain their question/instruction-cluster bootstraps.
  JudgeBench consistent-only accuracy recomputes the correct-and-consistent
  numerator and consistent denominator within every bootstrap draw.
- JudgeBench's main `position.csv` retains the original all-presentation
  denominator. `position_valid_only.csv` is an additional, explicitly labeled
  conditional diagnostic; it does not replace the original result.
- MT-Bench retains ties as a label for full-sample agreement and excludes the
  five pairs without two parseable verdicts. The two orders each receive half
  weight, and its intervals resample question clusters.
- FC pointwise ties receive half credit. Forced pairwise accuracy uses the
  declared winner. Its 5,000-draw bootstrap preserves the original ordered
  first-tool clusters and both presentations of each item.
- EPITOME retains its original point estimates; this package does not add
  confidence intervals to those analyses.

The five documented interval discrepancies are listed in
[validation.md](validation.md). No seed was selected to force agreement with
the manuscript. The saved figure under `results/epitome/` is retained as an
existing artifact; the runner verifies its underlying numerical analyses and
does not perform a pixel-level figure comparison.

## Understanding status

| Status | Meaning | Exit code |
|---|---|---|
| `passed` | Input and numerical checks passed; no configured reference differences were found. | 0 |
| `passed_with_differences` | Checks passed, with explicit manuscript/reference discrepancies requiring review. | 0 |
| `failed` | Missing/changed input, failed analysis, failed numerical check, or an invalid benchmark report. | Nonzero |

`passed_with_differences` is not a claim that every printed manuscript number
matched. The report preserves the original value, the deterministic recomputed
value, and the reason for each discrepancy.

## Updating the package

When intentionally changing source, data, or reference results, first inspect
the change and its provenance, then regenerate the integrity manifest with
`python tools/build_manifest.py`. Re-run the analyses and review all differences.
Do not regenerate the manifest merely to bypass an unexplained integrity error.

The runner tests can be executed with:

```sh
python -m unittest discover -s tests -v
```
