# LLMBar result map

`results.md` and `flip_examples_neighbor.csv` are the previously released artifacts. The offline entry point regenerates them byte for byte from the frozen official data and saved judgments. The additional CSV tables expose the same report values in machine-readable form.

| File | Quantity |
|---|---|
| `results.md` | All original tables, including subgroup results and token bookkeeping. |
| `accuracy.csv` | Per-prompt, per-subset agreement and both-orders accuracy. |
| `position.csv`, `flip_direction.csv` | Position preference, consistency, and directions of order-dependent flips. |
| `noise_floor.csv` | Swap disagreement minus identical-rerun disagreement at T=0. |
| `prompt_effect.csv` | Matched changes from vanilla to reasoning-first or Rules. |
| `t07_repeat.csv` | Descriptive supplementary sampling results at T=0.7. |
| `length.csv` | Descriptive split by whether the preferred response is longer. |
| `flip_examples_neighbor.csv` | Vanilla Neighbor examples with order-dependent verdicts. |
| `metrics.json` | Sample sizes, call counts, and headline estimates checked by reproduction. |

See [the benchmark README](../../benchmarks/llmbar/README.md) for input provenance and the offline command. Reproduction emits its log and a `reproduction.json` receipt only in the caller's chosen output directory.
