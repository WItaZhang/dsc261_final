# JudgeBench result map

The four original CSV tables and `summary.md` are the previously released results, preserved without editing. The reproduction entry point regenerates all four CSVs exactly from `benchmarks/judgebench/data/` and `benchmarks/judgebench/records/deepseek-flash/`.

| File | Quantity |
|---|---|
| `accuracy.csv` | Per-prompt agreement and both-orders accuracy, overall and by domain/source model. |
| `position.csv` | Original first-slot rate, consistency, stable errors, and swap disagreements. First-slot rate includes every presentation in its denominator. |
| `prompt_effects.csv` | Paired accuracy differences between prompts. |
| `noise_floor.csv` | Swap and prompt disagreement compared with identical reruns. |
| `summary.md` | Previously released narrative view of those four tables and bookkeeping. |
| `consistent_only.csv` | Newly archived conditional accuracy and its explicit 2,000-resample, seed-0 question-cluster bootstrap CI. |
| `position_valid_only.csv` | Additional diagnostic conditioning first-slot rates on valid slot choices; this does not replace `position.csv`. |
| `metrics.json` | Machine-readable counts and headline estimates used by the reproduction checks. |

The consistent-only counts match the manuscript: direct 373/485 and reasoning-first 512/558. Regenerated intervals are [72.7, 80.8] and [89.3, 94.1] percent, compared with the manuscript's [73.2, 80.7] and [89.3, 94.0]. The earlier CI procedure was not archived. These discrepancies need manuscript reconciliation and are exposed in the reproduction receipt; they are not treated as exact matches.

See [the benchmark README](../../benchmarks/judgebench/README.md) for the offline command, definitions, and collection limits. Generated `analysis.log` and `reproduction.json` go to the caller's chosen output directory.
