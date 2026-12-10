# LLMBar: instruction-following judgments

This benchmark compares three judge prompts on 419 human-curated response pairs. It measures reference agreement, candidate-order sensitivity, rerun variability, prompt effects, and descriptive length differences using saved DeepSeek judgments.

## Reproduce offline

Install the repository's locked environment first. From the repository root, run:

```sh
.venv/bin/python benchmarks/llmbar/reproduce.py --output /tmp/llmbar-reproduced
```

The output path must be absolute and new or empty. The command needs no network connection, API key, or model calls. It reads the frozen data and records without changing them, writes all generated files under the requested output directory, and exits nonzero if a check fails. `reproduction.json` records each check and the overall result. The analysis uses NumPy and pandas; the repository environment pins their versions.

Checks cover input SHA-256 hashes, dataset IDs and labels for every saved judgment, sample and call counts, headline accuracy and both-orders scores, and byte-for-byte agreement with the previously released report and flip examples. The full report comparison covers subgroup results, prompt gains, order and rerun statistics, the T=0.7 probe, length comparisons, and token counts.

## Files

| Location | Contents |
|---|---|
| `data/` | Five official LLMBar subsets, frozen at upstream commit `900616bff90b6c6c8e1681f7d079250637c55992`. |
| [data/provenance.json](data/provenance.json) | Immutable source URLs, download date, row counts, and SHA-256 for each dataset file. |
| `records/judgments.jsonl` | 3,771 main judgments: three prompts × 419 pairs × two orders plus one identical rerun. |
| `records/judgments_t07.jsonl` | 1,800 supplementary judgments: three prompts × 100 stratified pairs × two orders × three samples. |
| `records/config.json` | Saved prompts, token budgets, model identifier, temperatures, and collection dates. |
| `inputs.sha256.json` | Integrity manifest for the frozen inputs and records. |
| [../../results/llmbar/](../../results/llmbar/) | Released report and derived tables; these are references, not judge inputs. |
| `analyze.py` | Offline statistical analysis. |
| `run_judge.py` | Original online collection code, retained for provenance; reproduction does not import or run it. |

The upstream dataset is [princeton-nlp/LLMBar](https://github.com/princeton-nlp/LLMBar). The frozen subsets contain Natural 100, Neighbor 134, GPTInst 92, GPTOut 47, and Manual 46 items. Their IDs and labels are checked against both saved judgment files before analysis.

## Generated outputs and definitions

The output directory contains `results.md`, `accuracy.csv`, `position.csv`, `flip_direction.csv`, `noise_floor.csv`, `prompt_effect.csv`, `t07_repeat.csv`, `length.csv`, `flip_examples_neighbor.csv`, `metrics.json`, `analysis.log`, and `reproduction.json`.

Accuracy averages the two candidate orders. Both-orders accuracy requires both verdicts to match the reference. Unparseable verdicts count as wrong. Confidence intervals use 2,000 percentile bootstrap resamples of instruction clusters, with seed 0; 419 pairs correspond to 418 unique instructions. Paired prompt differences preserve each item's two orders. Length comparisons and the T=0.7 probe are descriptive and do not isolate a causal length effect.

For analysis without the release checks, use an explicit output directory:

```sh
.venv/bin/python benchmarks/llmbar/analyze.py --output /tmp/llmbar-analysis
```

## Collection scope and limitations

The saved collection requested the `deepseek-chat` alias on 2026-12-07, described in the original report as DeepSeek V4.1 Flash with thinking disabled. Main judgments use temperature 0; the supplementary run uses 0.7. Service aliases can change, so recollecting judgments is distinct from reproducing this archived analysis.

The two prompts `vanilla` and `rules` use the official LLMBar prompt variants; `reasoning_first` adds explicit task analysis and a longer output budget. The resulting difference does not isolate internal reasoning alone. Subsets differ in composition, and all conclusions are limited to the archived model configuration and prompts.
