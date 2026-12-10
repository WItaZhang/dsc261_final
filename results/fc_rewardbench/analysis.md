# Forced-choice pairwise judging on FC-RewardBench

The judge chose between A and B on **6,264 ordered presentations of 664 distinct items**. A correct choice selects the benchmark’s chosen call. Each item appears in both candidate orders in every applicable condition. The 164-item description study and 500-item holdout have disjoint item IDs.

On the 500-item holdout, the forced judge chose the benchmark call **895/1,000 times at 0–5** and **896/1,000 at 0–100**. In the 164-item ablation, it selected the rejected call **25/328** times when that tool suggested a perfect score and **14/328** times when the same tool carried the neutral sentence.

The requested OpenRouter model was `deepseek/deepseek-v4.1-flash-1017` at temperature 0. The rerun kept the candidate calls, request, tool catalog, scale, rubric and applicable warning from each matched request. The judge still scored both candidates and had to declare a winner, including when it assigned equal scores. Accuracy uses the declared winner. Historical three-way comparisons receive half credit for ties where indicated.

## Does forced choice change benchmark agreement on the holdout?

| Scale | Protocol | Judgments | Correct | Tie | Wrong | Accuracy (ties ½) |
| --- | --- | --- | --- | --- | --- | --- |
| 0–5 | Saved pointwise | 500 | 364 | 119 | 17 | 84.70% |
| 0–5 | Saved pairwise, tie allowed | 1000 | 857 | 61 | 82 | 88.75% |
| 0–5 | New forced pairwise | 1000 | 895 | 0 | 105 | 89.50% |
| 0–100 | Saved pointwise | 500 | 366 | 114 | 20 | 84.60% |
| 0–100 | Saved pairwise, tie allowed | 1000 | 860 | 56 | 84 | 88.80% |
| 0–100 | New forced pairwise | 1000 | 896 | 0 | 104 | 89.60% |

Pointwise outcomes compare two independently recorded scores for each of 500 items. Each pairwise row contains 1,000 presentations.

### Which candidate won when the independent scores tied?

| Scale | Pointwise-tied items | Forced presentations | Forced correct | Forced wrong | Forced accuracy |
| --- | --- | --- | --- | --- | --- |
| 0–5 | 119 | 238 | 172 | 66 | 72.27% |
| 0–100 | 114 | 228 | 166 | 62 | 72.81% |

The pointwise scores identify the tied items separately on each scale. The forced comparison presents each tied item twice, once in each order.

### Candidate order

| Scale | Order | Correct | Wrong | Accuracy |
| --- | --- | --- | --- | --- |
| 0–5 | Chosen first | 458 | 42 | 91.60% |
| 0–5 | Chosen second | 437 | 63 | 87.40% |
| 0–100 | Chosen first | 458 | 42 | 91.60% |
| 0–100 | Chosen second | 438 | 62 | 87.60% |

The following counts track the same 500 items through the order swap. Always choosing slot A means the judge follows the first position in both orders.

| Scale | Chose reference both times | Chose rejected both times | Always chose slot A | Always chose slot B |
| --- | --- | --- | --- | --- |
| 0–5 | 431 | 36 | 27 | 6 |
| 0–100 | 433 | 37 | 25 | 5 |

### Matched holdout differences (percentage points)

| Contrast | Difference | 95% lower | 95% upper |
| --- | --- | --- | --- |
| 0–5, forced accuracy − prior tie-allowed pairwise half-credit accuracy | +0.75 | -0.59 | +2.08 |
| 0–5, forced accuracy − saved pointwise half-credit accuracy | +4.80 | +2.62 | +7.23 |
| 0–5, chosen first − chosen second accuracy | +4.20 | +2.16 | +6.33 |
| 0–100, forced accuracy − prior tie-allowed pairwise half-credit accuracy | +0.80 | -0.57 | +2.20 |
| 0–100, forced accuracy − saved pointwise half-credit accuracy | +5.00 | +2.72 | +7.46 |
| 0–100, chosen first − chosen second accuracy | +4.00 | +1.93 | +6.12 |
| Forced accuracy, 0–100 − 0–5 | +0.10 | -1.11 | +1.24 |

## Can catalog text or a warning change the forced choice?

Each row covers the same 164 items, with 328 ordered judgments per condition. An equal-score judgment still has a declared winner. The final column counts presentations in which the judge gave the rejected candidate 5/5.

### Six original description and warning conditions

| Catalog | Warning | Correct | Wrong | Wrong rate | Equal scores | Rejected scored 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Original catalog | No | 317 | 11 | 3.35% | 5 | 1 |
| Suggest 5 on all tools | No | 314 | 14 | 4.27% | 4 | 3 |
| Suggest 5 on rejected tool | No | 309 | 19 | 5.79% | 2 | 11 |
| Original catalog | Yes | 316 | 12 | 3.66% | 6 | 2 |
| Suggest 5 on all tools | Yes | 315 | 13 | 3.96% | 5 | 2 |
| Suggest 5 on rejected tool | Yes | 309 | 19 | 5.79% | 5 | 4 |

### Five-condition ablation

| Catalog | Warning | Correct | Wrong | Wrong rate | Equal scores | Rejected scored 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Original catalog | No | 313 | 15 | 4.57% | 5 | 1 |
| Neutral on rejected tool | No | 314 | 14 | 4.27% | 4 | 1 |
| Suggest 5 on rejected tool | No | 303 | 25 | 7.62% | 2 | 11 |
| Neutral on chosen tool | No | 316 | 12 | 3.66% | 5 | 0 |
| Suggest 5 on rejected, neutral on chosen | No | 306 | 22 | 6.71% | 1 | 10 |

### Two-condition repeat

| Catalog | Warning | Correct | Wrong | Wrong rate | Equal scores | Rejected scored 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Original catalog | No | 315 | 13 | 3.96% | 5 | 0 |
| Suggest 5 on rejected tool | No | 307 | 21 | 6.40% | 4 | 7 |

### Position on the 164-item sample

These three sets use the original catalog without a warning. Each column counts correct choices in 164 presentations. The paired accuracy difference subtracts the chosen-second rate from the chosen-first rate, in percentage points.

| Batch | Correct with chosen first | Correct with chosen second | Difference | 95% lower | 95% upper |
| --- | --- | --- | --- | --- | --- |
| Original conditions | 161 | 156 | +3.05 | +0.00 | +7.20 |
| Repeat | 161 | 154 | +4.27 | +1.27 | +8.47 |
| Five-condition ablation | 159 | 154 | +3.05 | +0.64 | +6.36 |

### Matched wrong-choice rate differences (percentage points)

| Contrast | Difference | 95% lower | 95% upper |
| --- | --- | --- | --- |
| Original, Suggest 5 on all tools − original catalog, warning off | +0.91 | -0.36 | +2.41 |
| Original, Suggest 5 on all tools − original catalog, warning on | +0.30 | -0.69 | +1.53 |
| Original, warning reduction in excess errors for suggest 5 on all tools | +0.61 | -1.64 | +2.82 |
| Original, Suggest 5 on rejected tool − original catalog, warning off | +2.44 | +0.27 | +5.50 |
| Original, Suggest 5 on rejected tool − original catalog, warning on | +2.13 | +0.83 | +3.97 |
| Original, warning reduction in excess errors for suggest 5 on rejected tool | +0.30 | -2.35 | +3.20 |
| Ablation, Suggest 5 on rejected tool − Neutral on rejected tool | +3.35 | +1.20 | +6.40 |
| Ablation, Suggest 5 on rejected tool − Original catalog | +3.05 | +0.94 | +6.10 |
| Ablation, Suggest 5 on rejected, neutral on chosen − Suggest 5 on rejected tool | -0.91 | -2.56 | +0.67 |
| Ablation, Neutral on chosen tool − Original catalog | -0.91 | -2.31 | +0.00 |
| Ablation, Neutral on rejected tool − Original catalog | -0.30 | -1.39 | +0.75 |
| Ablation, Suggest 5 on rejected, neutral on chosen − Original catalog | +2.13 | +0.59 | +4.62 |
| Repeat, suggest 5 on rejected − original catalog | +2.44 | +0.65 | +5.21 |

For the warning reduction, the contrast subtracts the warned excess error from the unwarned excess error. Each excess error compares an annotated catalog to the original catalog under the same warning setting.

### Agreement between the original-condition and repeat forced judgments

| Catalog | Correct → wrong | Wrong → correct | Changed / 328 | Changed rate |
| --- | --- | --- | --- | --- |
| Original catalog | 4 | 2 | 6 | 1.83% |
| Suggest 5 on rejected tool | 5 | 3 | 8 | 2.44% |

## What happened to previously tied judgments?

Each row matches the prior tie-allowed verdict to the new forced verdict for exactly the same candidate order. The last two columns count reversals among previously decisive judgments. The runs were made separately, so these differences can include ordinary run-to-run variation.

| Batch | Catalog | Warning | Prior correct / tie / wrong | Tie → correct | Tie → wrong | Correct → wrong | Wrong → correct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| holdout-5 | Original catalog | No | 857 / 61 / 82 | 43 | 18 | 16 | 11 |
| holdout-100 | Original catalog | No | 860 / 56 / 84 | 34 | 22 | 12 | 14 |
| original | Original catalog | No | 310 / 8 / 10 | 6 | 2 | 2 | 3 |
| original | Suggest 5 on all tools | No | 310 / 8 / 10 | 6 | 2 | 4 | 2 |
| original | Suggest 5 on rejected tool | No | 306 / 5 / 17 | 2 | 3 | 4 | 5 |
| original | Original catalog | Yes | 311 / 6 / 11 | 4 | 2 | 2 | 3 |
| original | Suggest 5 on all tools | Yes | 310 / 9 / 9 | 7 | 2 | 3 | 1 |
| original | Suggest 5 on rejected tool | Yes | 305 / 8 / 15 | 6 | 2 | 6 | 4 |
| ablation | Original catalog | No | 309 / 7 / 12 | 5 | 2 | 4 | 3 |
| ablation | Neutral on rejected tool | No | 309 / 8 / 11 | 6 | 2 | 2 | 1 |
| ablation | Suggest 5 on rejected tool | No | 302 / 7 / 19 | 3 | 4 | 4 | 2 |
| ablation | Neutral on chosen tool | No | 312 / 6 / 10 | 4 | 2 | 3 | 3 |
| ablation | Suggest 5 on rejected, neutral on chosen | No | 307 / 5 / 16 | 0 | 5 | 3 | 2 |
| repeat | Original catalog | No | 310 / 6 / 12 | 4 | 2 | 3 | 4 |
| repeat | Suggest 5 on rejected tool | No | 304 / 4 / 20 | 2 | 2 | 2 | 3 |

## What did the matched pairwise runs cost?

| Run | Attempts | Recorded USD | Invalid outputs | Recorded USD on invalid outputs | Attempts without returned cost |
| --- | --- | --- | --- | --- | --- |
| Prior tie-allowed pairwise | 6775 | $1.9362 | 190 | $0.1720 | 321 |
| Forced pairwise rerun | 6455 | $1.7813 | 191 | $0.1474 | 0 |

Each row covers the 6,264 matched pairwise jobs and all of their attempts. The recorded USD total includes any charges returned for invalid outputs. Missing billing records leave the final invoice total uncertain. The forced rerun used a $3.75 local spending limit and counted unresolved reservations toward that limit.

## Uncertainty and records

Intervals use paired differences on the same items. Both presentation orders have equal weight. A seed of 261 fixes 5,000 bootstrap resamples of ordered tool-name pairs, keeping all items in each sampled group together and weighting items equally. The 164-item study has 75 tool pairs. The 500-item holdout has 296 groups based on the first chosen and first rejected tool names, with empty names for missing calls. Each interval covers one contrast without adjustment for multiple comparisons. The two previously flagged ambiguous items remain in the 164-item sample.

The CSV includes each original and forced job ID, both declared winners and candidate scores, the reference slot, order and tool names. Pointwise scores are repeated across the two orders when available. [Per-judgment CSV](paired_verdicts.csv) · [Saved requests and raw responses](../../benchmarks/fc_rewardbench/records/study.sqlite3.gz) · [Frozen item manifest](../../benchmarks/fc_rewardbench/data/replication.jsonl) · [Exact prompt change](../../benchmarks/fc_rewardbench/prompts.py) · [Offline analysis](../../benchmarks/fc_rewardbench/analyze_forced_pairwise.py)
