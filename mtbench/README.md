# MT-Bench: Position, Length, and Self-Preference Bias

Owner: Shiyi Wang

This folder audits DeepSeek as a pairwise LLM judge on MT-Bench Human Judgments. It measures agreement with human experts, position consistency under order swaps, order effects beyond rerun noise, length (verbosity) bias, and self-preference with a control judge.

## Files

| File | Description |
|---|---|
| `mtbench_judge.py` | End-to-end script: downloads the data, samples pairs, calls the judge, and runs all analyses |
| `raw_outputs.jsonl` | Cached judge outputs for the main run (500 pairs × 2 orders = 1,000 calls) |
| `raw_repeats.jsonl` | Cached outputs for repeated sampling (100 pairs × 2 orders × 5 runs = 1,000 calls) |
| `results_by_pair.csv` | Per-pair verdicts and metadata used in the analysis |

## Setup

- **Dataset**: [`lmsys/mt_bench_human_judgments`](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments), `human` split (3,355 expert votes → 1,814 unique pairs), downloaded automatically. The `gpt4_pair` split provides the original GPT-4 judgments used as a second judge.
- **Judge**: DeepSeek V4 Flash, non-thinking mode, called via the `deepseek-chat` alias; queried November 18, 2026.
- **Main run**: temperature 0, 500 randomly sampled pairs (seed 0), each judged in both orders; 495 had parseable verdicts.
- **Repeated sampling**: first 100 sampled pairs, temperature 0.7, 5 runs per order.
- **Prompt**: FastChat-style pairwise judge prompt; verdicts parsed from `[[A]]`, `[[B]]`, `[[C]]` (tie).
- **Uncertainty**: 95% bootstrap confidence intervals, resampled by question, since pairs from the same question are correlated.

## How to run

```bash
pip install datasets openai pandas numpy statsmodels
```

**Reproduce the analysis from cached outputs (no API calls, no cost):**

```bash
python mtbench_judge.py --n 500 --analyze-only
```

**Rerun the judge from scratch** (requires a DeepSeek API key; calls already in the cache files are skipped):

```bash
export DEEPSEEK_API_KEY=your_key        # Windows cmd: set DEEPSEEK_API_KEY=your_key
python mtbench_judge.py --n 500             # main run
python mtbench_judge.py --n 500 --repeats   # adds repeated sampling
```

On Windows, if you see `OMP: Error #15`, run `set KMP_DUPLICATE_LIB_OK=TRUE` first.

## Key results

| Metric | Result |
|---|---|
| Agreement with human majority (consistent, non-tie pairs, n = 311) | 90.7% |
| Position consistency | 88.1% [85.2, 90.9] |
| Inconsistent pairs choosing first vs. second slot in both orders | 35 vs. 6 (of 59) |
| Consistency: humans unanimous vs. split | 92.2% vs. 83.5% |
| Order effect beyond rerun noise (T = 0.7) | +6.0 pp [2.6, 10.0] |
| Length coefficient, controlling for human verdict | β = 0.375 [0.102, 0.648] (≈ +30% odds when length doubles) |
| GPT-4 self-preference vs. humans | +7.7 pp [4.9, 10.5] |
| GPT-4 self-preference minus DeepSeek baseline (222 shared pairs) | −0.5 pp [−4.2, 2.9] |

## Notes

- The `deepseek-chat` alias may point to different model versions over time, so results are tied to the query date above.
- Pairs were randomly sampled rather than stratified; all strata have enough pairs for analysis.
- Human preference is the reference, not objective correctness.
