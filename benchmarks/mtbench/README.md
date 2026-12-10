# MT-Bench: judgments, order effects and reference agreement

This package recomputes the MT-Bench contribution from saved DeepSeek judgments. It includes 500 sampled pairs, both presentation orders, repeated samples for 100 pairs, and the public human/GPT-4 reference metadata needed for the authorship comparison.

## Reproduce

From the repository root, install the shared `requirements.txt`, then run:

```sh
python benchmarks/mtbench/reproduce.py --output /tmp/mtbench-reproduced
```

The output path must be absolute, new or empty, and must not overwrite this package or its archived results. No API key, network connection, `datasets`, or `openai` installation is needed. Dependencies are NumPy, pandas, SciPy and statsmodels, pinned by the repository environment. The command returns zero when the numerical checks pass and a nonzero exit code on failure.

The output contains `results_by_pair.csv`, `summary.json`, `analysis.log` and `reproduction.json`. The manifest checks the 495 valid pairs, agreement and order statistics, the 222-pair controlled authorship comparison, repeated-sampling effects, and the complete archived per-pair table. A `passed_with_differences` status means those checks passed but a paper interval differs from the deterministic recomputation; each difference is listed explicitly.

## Files and provenance

| Location | Contents |
|---|---|
| `data/pairs.jsonl` | Original 500 sampled pairs, human labels and response texts; sample seed 0 |
| `data/reference_judgments.jsonl` | Only the human/GPT-4 metadata rows and columns needed for GPT-vs-non-GPT comparisons |
| `data/provenance.json` | Fixed Hugging Face revision, source URLs, hashes and row counts for that metadata |
| `records/raw_outputs.jsonl` | Original 1,000 main judge responses |
| `records/raw_repeats.jsonl` | Original repeated-sampling responses |
| `config/run.json` | Model alias, collection date and inference settings |
| `mtbench_judge.py` | Original parsing/statistical routines and historical collection helpers |
| `../../results/mtbench/` | Archived per-pair table and this release's recomputed summaries |

The public reference source is [MT-Bench Human Judgments](https://huggingface.co/datasets/lmsys/mt_bench_human_judgments), revision `f7d2896d2cc5d80f8b55c2bbc722613555233c25`, under CC-BY-4.0. The bundled metadata contains 1,949 human rows and 1,070 GPT-4 rows, selected from the 3,355-row human and 2,400-row GPT-4 splits. Only valid winner labels and comparisons between a GPT-prefixed and a non-GPT model are retained. Response text is unnecessary for this comparison and is omitted from that metadata file. The original 500 sampled conversations remain in `pairs.jsonl`.

## Statistical definitions and differences from the draft

Verdicts are mapped back to candidate identity after swapping. Five pairs without two parseable verdicts are excluded. Full-sample agreement gives each order half weight and treats a tie as a distinct label; it is **63.9% over 495 pairs**. Agreement after selecting consistent, non-tie pairs is **90.7% over 311 pairs**.

Confidence intervals use 2,000 question-cluster bootstrap samples with seed 0. The newly implemented full-sample interval is **[59.8%, 68.2%]**, compared with [59.6%, 68.2%] in the draft. The point estimate is unchanged. Its computation is now included rather than left to an unrecorded supplementary calculation.

The historical GPT-4 comparison iterated over Python sets. This release sorts comparison keys before resampling so results do not depend on `PYTHONHASHSEED`. The GPT-4-minus-human estimate remains **7.7 pp**, with interval **[5.0, 10.3]** rather than the draft's [4.9, 10.5]. The controlled estimate remains **−0.5 pp**, with interval **[−4.0, 2.9]** rather than [−4.2, 2.9]. The manifest retains both values; it does not treat the draft intervals as reproduced.

The judge was queried on November 18, 2026 through the `deepseek-chat` alias, documented in the original release as DeepSeek V4 Flash, non-thinking mode. Main judgments use temperature 0; repeat samples use 0.7. Human preference is the reference, not objective correctness. New API queries may differ as the alias or backend changes. Reproduction does not call the historical collection helpers.
