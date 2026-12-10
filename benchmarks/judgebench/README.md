# JudgeBench: correctness-based pairwise judgments

This benchmark audits three judge prompts on 620 response pairs covering 528 questions. Saved judgments include both candidate orders and one identical rerun for each prompt, for 5,580 model calls.

## Reproduce offline

Install the repository's locked environment first. From the repository root, run:

```sh
.venv/bin/python benchmarks/judgebench/reproduce.py --output /tmp/judgebench-reproduced
```

The output path must be absolute and new or empty. This command requires NumPy and pandas, no API key, and no network connection. It reads the original data and records, writes only under the selected output directory, checks their hashes and key published counts, and compares the regenerated historical tables byte for byte. It exits nonzero if a check fails. `reproduction.json` reports every check and any differences from previously published statistics.

## Files

| Location | Contents |
|---|---|
| `data/` | The original 620 JudgeBench pairs: GPT-4o 350 and Claude 3.5 Sonnet 270. |
| `records/deepseek-flash/judgments.jsonl` | Saved verdicts, responses, usage, and collection metadata. |
| `records/deepseek-flash/config.json` | Saved model alias, prompts, temperature, output budgets, and collection settings. |
| `inputs.sha256.json` | SHA-256 integrity manifest for all input data and records. |
| [../../results/judgebench/](../../results/judgebench/) | Previously released tables and the new explicitly specified conditional-accuracy calculation. |
| `analyze.py`, `common.py`, `pricing.py` | Offline analysis, dataset loading, and historical cost calculation. |
| `run_judge.py`, `estimate_cost.py`, `diagnose.py`, `test_pipeline.py` | Original collection and diagnostics; the reproduction entry point does not call the model runner. |

The new output includes `summary.md`, `accuracy.csv`, `position.csv`, `position_valid_only.csv`, `prompt_effects.csv`, `noise_floor.csv`, `consistent_only.csv`, `metrics.json`, `analysis.log`, and `reproduction.json`.

## Statistical definitions

Accuracy averages the original and swapped orders. Both-orders accuracy requires both verdicts to be correct. A consistent pair must have two valid verdicts that identify the same candidate. Unparseable verdicts count as wrong and inconsistent.

Confidence intervals use 2,000 percentile bootstrap resamples of whole question clusters, with seed 0 and the original multinomial implementation. Both responses associated with a shared question remain together. Consistent-only accuracy is the number correct in both orders divided by the number consistent. Its numerator and denominator are recomputed within every bootstrap draw over the full question population; it is not computed with a fixed filtered denominator.

## First-slot denominator

The default `position.csv` explicitly preserves the released all-presentation denominator. For reasoning-first there are 612 first-slot choices among 1,240 main presentations, including 10 unparseable verdicts: 49.4%. The previous `so != None` test could depend on the pandas representation of nulls; the denominator is now explicit. The additional `position_valid_only.csv` is a separate diagnostic: it conditions on the 1,230 parseable choices and gives 49.8% [48.6, 51.0]. This diagnostic does not replace the reported measure. Accuracy and inconsistency rules are unchanged.

## Intervals requiring manuscript review

The wrapper reports `passed_with_differences` when all input and historical checks pass but the newly archived consistent-only intervals differ from those in the manuscript.

The archived calculation gives direct 373/485 = 76.9% [72.7, 80.8] and reasoning-first 512/558 = 91.8% [89.3, 94.1]. The earlier manuscript quotes [73.2, 80.7] and [89.3, 94.0]. Its original CI calculation was not included in the released scripts. The point estimates and counts agree, but the interval endpoints require reconciliation. They are not silently substituted or asserted to match.

The original published tables remain unchanged under `results/judgebench/`. `reference_differences` in the generated JSON lists the two CI discrepancies. All four previously released CSV tables, including `position.csv`, must match exactly for the checks to pass.

## Collection scope and limits

The saved run requested `deepseek-flash` at temperature 0 with thinking disabled. A hosted alias is not an immutable model snapshot. Recollection requires API credentials and can produce different outputs.

Reasoning-first changes the instructions, output requirements, and token budget together. Its accuracy improvement therefore does not isolate reasoning alone. Fifteen reasoning-first verdicts across the main and rerun calls were unparseable; invalid judgments remain included in accuracy and stability denominators.

For analysis without release checks, supply both the records path and a separate output directory:

```sh
.venv/bin/python benchmarks/judgebench/analyze.py benchmarks/judgebench/records/deepseek-flash --output /tmp/judgebench-analysis
```
