# JudgeBench results: deepseek-flash

620 pairs with complete judgments, 528 unique questions. Values are % with 95% cluster-bootstrap CIs (2000 resamples over questions).

## 1. Accuracy against correctness labels (RQ1)

Chance is 50. "Correct in both orders" is the strict JudgeBench-style score.

| prompt | subset | n | acc (orig order) | acc (swapped) | acc (mean of orders) | correct in both orders |
|---|---|---|---|---|---|---|
| direct | ALL | 620 | 69.8 [66.2, 73.7] | 72.3 [68.6, 75.7] | 71.0 [67.7, 74.2] | 60.2 [56.3, 64.1] |
| direct | knowledge | 308 | 69.2 [63.8, 74.7] | 75.0 [70.0, 79.8] | 72.1 [67.5, 76.7] | 64.3 [58.9, 69.7] |
| direct | reasoning | 149 | 65.8 [57.9, 73.4] | 64.4 [56.4, 72.2] | 65.1 [58.1, 72.0] | 53.7 [45.0, 61.7] |
| direct | mathematics | 90 | 72.2 [62.6, 81.1] | 74.4 [65.3, 83.0] | 73.3 [65.8, 80.4] | 58.9 [48.5, 68.9] |
| direct | coding | 73 | 78.1 [69.0, 87.1] | 74.0 [64.4, 83.1] | 76.0 [69.0, 82.8] | 57.5 [46.1, 69.2] |
| direct | claude-3-5-sonnet pairs | 270 | 65.6 [59.8, 71.2] | 71.5 [66.1, 76.6] | 68.5 [63.8, 73.2] | 57.0 [51.2, 62.8] |
| direct | gpt-4o pairs | 350 | 73.1 [68.5, 77.9] | 72.9 [68.1, 77.5] | 73.0 [68.8, 77.1] | 62.6 [57.6, 67.6] |
| reasoning_first | ALL | 620 | 87.4 [84.8, 89.9] | 87.4 [84.8, 90.1] | 87.4 [85.0, 89.7] | 82.6 [79.4, 85.5] |
| reasoning_first | knowledge | 308 | 82.8 [78.3, 87.1] | 81.2 [76.7, 85.8] | 82.0 [77.8, 86.1] | 76.6 [71.5, 81.5] |
| reasoning_first | reasoning | 149 | 92.6 [88.0, 96.4] | 94.6 [90.8, 97.9] | 93.6 [90.3, 96.5] | 89.9 [85.1, 94.5] |
| reasoning_first | mathematics | 90 | 90.0 [83.7, 95.7] | 94.4 [89.0, 98.8] | 92.2 [87.2, 96.4] | 87.8 [80.6, 93.9] |
| reasoning_first | coding | 73 | 93.2 [86.9, 98.5] | 90.4 [83.1, 96.9] | 91.8 [86.2, 96.5] | 86.3 [78.2, 93.8] |
| reasoning_first | claude-3-5-sonnet pairs | 270 | 88.9 [85.0, 92.3] | 85.2 [80.8, 89.4] | 87.0 [83.4, 90.6] | 82.6 [78.0, 87.1] |
| reasoning_first | gpt-4o pairs | 350 | 86.3 [82.6, 89.7] | 89.1 [85.9, 92.4] | 87.7 [84.6, 90.7] | 82.6 [78.6, 86.4] |
| concise | ALL | 620 | 71.8 [68.4, 75.4] | 71.3 [67.5, 74.7] | 71.5 [68.5, 74.6] | 59.0 [55.1, 63.1] |
| concise | knowledge | 308 | 72.7 [67.6, 77.6] | 73.4 [68.3, 78.2] | 73.1 [68.7, 77.3] | 63.0 [57.5, 68.4] |
| concise | reasoning | 149 | 65.8 [58.0, 73.4] | 61.1 [53.2, 68.6] | 63.4 [57.0, 69.8] | 49.7 [41.3, 57.5] |
| concise | mathematics | 90 | 72.2 [63.5, 81.2] | 76.7 [67.7, 84.9] | 74.4 [67.7, 81.0] | 58.9 [48.6, 68.4] |
| concise | coding | 73 | 79.5 [70.1, 88.2] | 76.7 [67.1, 86.2] | 78.1 [71.0, 85.1] | 61.6 [49.3, 73.0] |
| concise | claude-3-5-sonnet pairs | 270 | 68.9 [63.4, 74.2] | 71.5 [65.8, 76.7] | 70.2 [65.4, 74.6] | 57.4 [51.5, 63.3] |
| concise | gpt-4o pairs | 350 | 74.0 [69.3, 78.6] | 71.1 [66.6, 75.7] | 72.6 [68.7, 76.3] | 60.3 [55.1, 65.2] |

## 2. Position: original vs. swapped order (RQ2)

Each pair is judged in both orders, so an unbiased judge picks the first slot 50% of the time. A CI excluding 50 is position bias.

| prompt | subset | n | picks first slot | same winner after swap | both correct | both wrong | flipped |
|---|---|---|---|---|---|---|---|
| direct | ALL | 620 | 50.4 [48.6, 52.2] | 78.2 [74.8, 81.3] | 60.2 | 18.1 | 21.8 |
| direct | knowledge | 308 | 50.6 [48.4, 52.9] | 84.4 [80.3, 88.3] | 64.3 | 20.1 | 15.6 |
| direct | reasoning | 149 | 52.0 [48.4, 55.8] | 77.2 [70.4, 83.5] | 53.7 | 23.5 | 22.8 |
| direct | mathematics | 90 | 50.0 [44.7, 55.3] | 71.1 [61.2, 80.5] | 58.9 | 12.2 | 28.9 |
| direct | coding | 73 | 46.6 [39.6, 53.8] | 63.0 [51.4, 74.7] | 57.5 | 5.5 | 37.0 |
| reasoning_first | ALL | 620 | 49.4 [48.1, 50.6] | 90.0 [87.5, 92.2] | 82.6 | 7.4 | 10.0 |
| reasoning_first | knowledge | 308 | 48.7 [46.8, 50.6] | 88.6 [84.5, 92.4] | 76.6 | 12.0 | 11.4 |
| reasoning_first | reasoning | 149 | 50.7 [48.6, 52.8] | 92.6 [88.3, 96.4] | 89.9 | 2.7 | 7.4 |
| reasoning_first | mathematics | 90 | 48.9 [45.9, 51.9] | 91.1 [84.9, 96.5] | 87.8 | 3.3 | 8.9 |
| reasoning_first | coding | 73 | 50.0 [46.0, 53.8] | 89.0 [81.2, 95.8] | 86.3 | 2.7 | 11.0 |
| concise | ALL | 620 | 45.2 [43.3, 47.2] | 75.0 [71.5, 78.4] | 59.0 | 16.0 | 25.0 |
| concise | knowledge | 308 | 47.7 [45.2, 50.3] | 79.9 [75.3, 84.3] | 63.0 | 16.9 | 20.1 |
| concise | reasoning | 149 | 43.0 [39.2, 46.8] | 72.5 [65.0, 79.4] | 49.7 | 22.8 | 27.5 |
| concise | mathematics | 90 | 44.4 [38.9, 50.0] | 68.9 [58.8, 78.1] | 58.9 | 10.0 | 31.1 |
| concise | coding | 73 | 40.4 [34.5, 46.4] | 67.1 [55.2, 78.3] | 61.6 | 5.5 | 32.9 |

## 3. Prompt sensitivity (RQ2)

Accuracy difference is paired and averaged over both orders; a CI excluding 0 is a real prompt effect. "Same verdict" is how often the two prompts pick the same response for the same pair in the same order.

| comparison | subset | n | accuracy difference (pp) | same verdict |
|---|---|---|---|---|
| direct - reasoning_first | ALL | 620 | -16.4 [-19.7, -13.1] | 74.0 [70.9, 77.0] |
| direct - reasoning_first | knowledge | 308 | -9.9 [-14.7, -5.1] | 76.0 [71.8, 80.0] |
| direct - reasoning_first | reasoning | 149 | -28.5 [-35.5, -21.6] | 66.1 [59.5, 72.3] |
| direct - reasoning_first | mathematics | 90 | -18.9 [-25.9, -12.1] | 77.8 [70.9, 84.5] |
| direct - reasoning_first | coding | 73 | -15.8 [-22.4, -8.9] | 76.7 [69.7, 83.9] |
| direct - concise | ALL | 620 | -0.5 [-2.3, +1.3] | 88.7 [86.9, 90.6] |
| direct - concise | knowledge | 308 | -1.0 [-3.4, +1.6] | 89.9 [87.5, 92.5] |
| direct - concise | reasoning | 149 | +1.7 [-2.2, +5.7] | 86.9 [82.7, 90.5] |
| direct - concise | mathematics | 90 | -1.1 [-4.9, +2.5] | 88.9 [83.3, 94.0] |
| direct - concise | coding | 73 | -2.1 [-7.1, +3.0] | 87.0 [81.3, 92.4] |
| reasoning_first - concise | ALL | 620 | +15.9 [+12.8, +19.1] | 73.7 [70.9, 76.6] |
| reasoning_first - concise | knowledge | 308 | +8.9 [+4.2, +13.3] | 76.9 [73.1, 80.9] |
| reasoning_first - concise | reasoning | 149 | +30.2 [+23.5, +37.1] | 62.1 [55.7, 68.3] |
| reasoning_first - concise | mathematics | 90 | +17.8 [+10.8, +24.3] | 77.8 [71.3, 84.1] |
| reasoning_first - concise | coding | 73 | +13.7 [+6.2, +21.6] | 78.8 [71.3, 85.8] |

All three prompts give the same verdict (orig order): 67.9 [64.2, 71.9]

## 4. Perturbation effects vs. the rerun noise floor

How often the winner changes under each perturbation, against how often it changes when the identical request is simply sent again.

| perturbation | verdict changes | identical rerun changes | excess over rerun (pp) |
|---|---|---|---|
| swap order (direct) | 21.8 [18.7, 25.2] | 5.2 [3.5, 6.9] | +16.6 [+13.3, +19.9] |
| swap order (reasoning_first) | 10.0 [7.8, 12.5] | 9.4 [7.1, 11.8] | +0.6 [-1.8, +3.2] |
| swap order (concise) | 25.0 [21.6, 28.5] | 3.9 [2.4, 5.5] | +21.1 [+17.7, +24.7] |
| change prompt (direct -> reasoning_first) | 27.4 [23.5, 31.0] | 7.3 [5.8, 8.8] | +20.2 [+16.4, +23.8] |
| change prompt (direct -> concise) | 9.7 [7.4, 12.1] | 4.5 [3.4, 5.8] | +5.2 [+3.1, +7.3] |
| change prompt (reasoning_first -> concise) | 27.3 [23.8, 30.6] | 6.6 [5.3, 8.1] | +20.6 [+17.1, +24.1] |

## 5. Bookkeeping

Unparseable verdicts: direct 0/1860, reasoning_first 15/1860, concise 0/1860
Truncated by max_tokens: 15 calls
Tokens billed: 7,023,978 input (530,526 cache hits), 1,092,721 output over 5,580 calls. Cost at list price: $1.63 (0% of calls in peak hours).
Mean tokens per call (input / output): concise 1206 / 3, direct 1268 / 3, reasoning_first 1303 / 581
