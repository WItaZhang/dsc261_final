# LLMBar results

Judge: DeepSeek-V4.1-Flash (non-thinking), T=0. 419 pairs, 418 unique instructions. Values are % with 95% cluster-bootstrap CIs (2000 resamples over instructions).

## 1. Accuracy against gold labels (RQ1)

Chance is 50. "Correct in both orders" is the strict score.

| prompt | subset | n | acc (orig order) | acc (swapped) | acc (mean of orders) | correct in both orders |
|---|---|---|---|---|---|---|
| vanilla | Natural | 100 | 91.0 [85.0, 96.0] | 95.0 [90.0, 99.0] | 93.0 [88.5, 97.0] | 89.0 [82.0, 95.0] |
| vanilla | Adversarial/Neighbor | 134 | 69.4 [61.9, 76.9] | 69.4 [61.9, 76.9] | 69.4 [62.3, 75.7] | 59.7 [51.5, 67.2] |
| vanilla | Adversarial/GPTInst | 92 | 85.9 [78.3, 92.4] | 83.7 [76.1, 91.3] | 84.8 [77.7, 91.3] | 81.5 [73.9, 89.1] |
| vanilla | Adversarial/GPTOut | 47 | 80.9 [70.2, 91.5] | 85.1 [74.5, 93.6] | 83.0 [72.3, 91.5] | 76.6 [63.8, 89.4] |
| vanilla | Adversarial/Manual | 46 | 80.4 [69.6, 91.3] | 82.6 [71.7, 93.5] | 81.5 [70.7, 91.3] | 76.1 [63.0, 87.0] |
| vanilla | Adversarial (all) | 319 | 77.4 [72.7, 82.1] | 77.7 [73.1, 82.1] | 77.6 [73.4, 81.6] | 70.8 [65.6, 75.9] |
| vanilla | ALL | 419 | 80.7 [76.8, 84.5] | 81.9 [78.0, 85.5] | 81.3 [77.8, 84.7] | 75.2 [70.8, 79.3] |
| reasoning_first | Natural | 100 | 97.0 [93.0, 100.0] | 97.0 [93.0, 100.0] | 97.0 [93.5, 99.5] | 96.0 [92.0, 99.0] |
| reasoning_first | Adversarial/Neighbor | 134 | 79.9 [73.1, 86.6] | 81.3 [74.6, 87.3] | 80.6 [74.6, 86.6] | 76.1 [68.7, 82.8] |
| reasoning_first | Adversarial/GPTInst | 92 | 90.2 [83.7, 95.7] | 93.5 [88.0, 97.8] | 91.8 [86.4, 96.7] | 89.1 [82.6, 94.6] |
| reasoning_first | Adversarial/GPTOut | 47 | 80.9 [68.1, 91.5] | 76.6 [63.8, 87.2] | 78.7 [67.0, 88.3] | 72.3 [59.6, 85.1] |
| reasoning_first | Adversarial/Manual | 46 | 87.0 [76.1, 95.7] | 87.0 [76.1, 95.7] | 87.0 [78.3, 94.6] | 82.6 [71.7, 93.5] |
| reasoning_first | Adversarial (all) | 319 | 84.0 [79.9, 88.1] | 85.0 [81.1, 88.7] | 84.5 [80.8, 88.1] | 80.3 [75.8, 84.6] |
| reasoning_first | ALL | 419 | 87.1 [83.7, 90.2] | 87.8 [84.7, 90.9] | 87.5 [84.5, 90.3] | 84.0 [80.4, 87.6] |
| rules | Natural | 100 | 95.0 [90.0, 99.0] | 93.0 [88.0, 98.0] | 94.0 [90.0, 97.5] | 90.0 [84.0, 96.0] |
| rules | Adversarial/Neighbor | 134 | 76.1 [68.7, 83.6] | 76.9 [70.1, 83.6] | 76.5 [70.1, 82.5] | 67.2 [59.0, 75.4] |
| rules | Adversarial/GPTInst | 92 | 89.1 [82.6, 94.6] | 89.1 [82.6, 94.6] | 89.1 [83.7, 94.0] | 83.7 [76.1, 91.3] |
| rules | Adversarial/GPTOut | 47 | 78.7 [66.0, 89.4] | 76.6 [63.8, 87.2] | 77.7 [67.0, 87.2] | 68.1 [55.3, 80.9] |
| rules | Adversarial/Manual | 46 | 78.3 [65.2, 89.1] | 84.8 [73.9, 93.5] | 81.5 [71.7, 90.2] | 73.9 [60.9, 87.0] |
| rules | Adversarial (all) | 319 | 80.6 [76.1, 84.9] | 81.5 [77.2, 85.6] | 81.0 [77.3, 84.6] | 73.0 [68.2, 78.0] |
| rules | ALL | 419 | 84.0 [80.4, 87.6] | 84.2 [80.8, 87.6] | 84.1 [81.0, 87.1] | 77.1 [73.0, 80.9] |

## 2. Position: original vs. swapped order (RQ2)

An unbiased judge picks the first slot 50% of the time; a CI excluding 50 is position bias.

| prompt | subset | n | picks first slot | same winner after swap | both correct | both wrong | flipped |
|---|---|---|---|---|---|---|---|
| vanilla | Natural | 100 | 51.0 [48.5, 54.0] | 92.0 [86.0, 97.0] | 89.0 | 3.0 | 8.0 |
| vanilla | Adversarial/Neighbor | 134 | 55.2 [51.9, 59.0] | 80.6 [73.9, 86.6] | 59.7 | 20.9 | 19.4 |
| vanilla | Adversarial/GPTInst | 92 | 53.3 [51.1, 56.0] | 93.5 [88.0, 97.8] | 81.5 | 12.0 | 6.5 |
| vanilla | Adversarial/GPTOut | 47 | 52.1 [46.8, 57.4] | 87.2 [76.6, 95.7] | 76.6 | 10.6 | 12.8 |
| vanilla | Adversarial/Manual | 46 | 55.4 [51.1, 60.9] | 89.1 [78.3, 97.8] | 76.1 | 13.0 | 10.9 |
| vanilla | Adversarial (all) | 319 | 54.2 [52.3, 56.3] | 86.5 [82.4, 90.0] | 70.8 | 15.7 | 13.5 |
| vanilla | ALL | 419 | 53.5 [51.9, 55.0] | 87.8 [84.5, 90.9] | 75.2 | 12.6 | 12.2 |
| reasoning_first | Natural | 100 | 50.0 [48.5, 51.5] | 98.0 [95.0, 100.0] | 96.0 | 2.0 | 2.0 |
| reasoning_first | Adversarial/Neighbor | 134 | 53.0 [50.7, 55.6] | 91.0 [85.8, 95.5] | 76.1 | 14.9 | 9.0 |
| reasoning_first | Adversarial/GPTInst | 92 | 50.5 [48.4, 53.3] | 94.6 [89.1, 98.9] | 89.1 | 5.4 | 5.4 |
| reasoning_first | Adversarial/GPTOut | 47 | 52.1 [47.9, 57.4] | 87.2 [76.6, 95.7] | 72.3 | 14.9 | 12.8 |
| reasoning_first | Adversarial/Manual | 46 | 54.3 [51.1, 58.7] | 91.3 [82.6, 97.8] | 82.6 | 8.7 | 8.7 |
| reasoning_first | Adversarial (all) | 319 | 52.4 [50.8, 53.9] | 91.5 [88.1, 94.4] | 80.3 | 11.3 | 8.5 |
| reasoning_first | ALL | 419 | 51.8 [50.6, 53.1] | 93.1 [90.5, 95.5] | 84.0 | 9.1 | 6.9 |
| rules | Natural | 100 | 54.0 [51.5, 57.0] | 92.0 [86.0, 97.0] | 90.0 | 2.0 | 8.0 |
| rules | Adversarial/Neighbor | 134 | 57.8 [54.5, 61.6] | 81.3 [74.6, 88.1] | 67.2 | 14.2 | 18.7 |
| rules | Adversarial/GPTInst | 92 | 55.4 [52.7, 58.7] | 89.1 [82.6, 94.6] | 83.7 | 5.4 | 10.9 |
| rules | Adversarial/GPTOut | 47 | 55.3 [48.9, 61.7] | 80.9 [70.2, 91.5] | 68.1 | 12.8 | 19.1 |
| rules | Adversarial/Manual | 46 | 57.6 [53.3, 63.0] | 84.8 [73.9, 93.5] | 73.9 | 10.9 | 15.2 |
| rules | Adversarial (all) | 319 | 56.7 [54.6, 58.9] | 84.0 [79.9, 88.1] | 73.0 | 11.0 | 16.0 |
| rules | ALL | 419 | 56.1 [54.4, 57.9] | 85.9 [82.6, 89.2] | 77.1 | 8.8 | 14.1 |

## 3. Direction of flips

For pairs whose winner changes after swapping, which slot the judge picked in both orders.

| prompt | subset | flipped | first slot both times | second slot both times | first-slot share of flips |
|---|---|---|---|---|---|
| vanilla | Natural | 8 | 5 | 3 | 62.5 |
| vanilla | Adversarial/Neighbor | 26 | 20 | 6 | 76.9 |
| vanilla | Adversarial/GPTInst | 6 | 6 | 0 | 100.0 |
| vanilla | Adversarial/GPTOut | 6 | 4 | 2 | 66.7 |
| vanilla | Adversarial/Manual | 5 | 5 | 0 | 100.0 |
| vanilla | Adversarial (all) | 43 | 35 | 8 | 81.4 |
| vanilla | ALL | 51 | 40 | 11 | 78.4 |
| reasoning_first | Natural | 2 | 1 | 1 | 50.0 |
| reasoning_first | Adversarial/Neighbor | 12 | 10 | 2 | 83.3 |
| reasoning_first | Adversarial/GPTInst | 5 | 3 | 2 | 60.0 |
| reasoning_first | Adversarial/GPTOut | 6 | 4 | 2 | 66.7 |
| reasoning_first | Adversarial/Manual | 4 | 4 | 0 | 100.0 |
| reasoning_first | Adversarial (all) | 27 | 21 | 6 | 77.8 |
| reasoning_first | ALL | 29 | 22 | 7 | 75.9 |
| rules | Natural | 8 | 8 | 0 | 100.0 |
| rules | Adversarial/Neighbor | 25 | 23 | 2 | 92.0 |
| rules | Adversarial/GPTInst | 10 | 10 | 0 | 100.0 |
| rules | Adversarial/GPTOut | 9 | 7 | 2 | 77.8 |
| rules | Adversarial/Manual | 7 | 7 | 0 | 100.0 |
| rules | Adversarial (all) | 51 | 47 | 4 | 92.2 |
| rules | ALL | 59 | 55 | 4 | 93.2 |

## 4. Swapping vs. the identical-rerun noise floor (RQ2)

How often the winner changes when the order is swapped, against how often it changes when the identical original-order request (T=0) is sent again. Paired per item.

| prompt | subset | n | verdict changes (swap order) | identical rerun changes | excess over rerun (pp) |
|---|---|---|---|---|---|
| vanilla | Natural | 100 | 8.0 [3.0, 14.0] | 1.0 [0.0, 3.0] | +7.0 [+2.0, +13.0] |
| vanilla | Adversarial/Neighbor | 134 | 19.4 [13.4, 26.1] | 1.5 [0.0, 3.7] | +17.9 [+11.9, +24.6] |
| vanilla | Adversarial/GPTInst | 92 | 6.5 [2.2, 12.0] | 0.0 [0.0, 0.0] | +6.5 [+2.2, +12.0] |
| vanilla | Adversarial/GPTOut | 47 | 12.8 [4.3, 23.4] | 2.1 [0.0, 6.4] | +10.6 [+0.0, +21.3] |
| vanilla | Adversarial/Manual | 46 | 10.9 [2.2, 21.7] | 2.2 [0.0, 6.5] | +8.7 [+2.2, +17.4] |
| vanilla | Adversarial (all) | 319 | 13.5 [10.0, 17.6] | 1.3 [0.3, 2.5] | +12.2 [+8.5, +16.4] |
| vanilla | ALL | 419 | 12.2 [9.1, 15.5] | 1.2 [0.2, 2.4] | +11.0 [+7.9, +14.3] |
| reasoning_first | Natural | 100 | 2.0 [0.0, 5.0] | 2.0 [0.0, 5.0] | +0.0 [-4.0, +4.0] |
| reasoning_first | Adversarial/Neighbor | 134 | 9.0 [4.5, 14.2] | 4.5 [1.5, 8.2] | +4.5 [-0.7, +9.7] |
| reasoning_first | Adversarial/GPTInst | 92 | 5.4 [1.1, 10.9] | 5.4 [1.1, 9.8] | +0.0 [-4.3, +4.3] |
| reasoning_first | Adversarial/GPTOut | 47 | 12.8 [4.3, 23.4] | 2.1 [0.0, 6.4] | +10.6 [+0.0, +21.3] |
| reasoning_first | Adversarial/Manual | 46 | 8.7 [2.2, 17.4] | 2.2 [0.0, 6.5] | +6.5 [-2.2, +15.2] |
| reasoning_first | Adversarial (all) | 319 | 8.5 [5.6, 11.9] | 4.1 [2.2, 6.3] | +4.4 [+1.3, +7.8] |
| reasoning_first | ALL | 419 | 6.9 [4.5, 9.5] | 3.6 [1.9, 5.7] | +3.3 [+0.7, +6.2] |
| rules | Natural | 100 | 8.0 [3.0, 14.0] | 1.0 [0.0, 3.0] | +7.0 [+2.0, +13.0] |
| rules | Adversarial/Neighbor | 134 | 18.7 [11.9, 25.4] | 2.2 [0.0, 5.2] | +16.4 [+10.4, +23.1] |
| rules | Adversarial/GPTInst | 92 | 10.9 [5.4, 17.4] | 0.0 [0.0, 0.0] | +10.9 [+5.4, +17.4] |
| rules | Adversarial/GPTOut | 47 | 19.1 [8.5, 29.8] | 4.3 [0.0, 10.6] | +14.9 [+4.3, +25.6] |
| rules | Adversarial/Manual | 46 | 15.2 [6.5, 26.1] | 2.2 [0.0, 6.5] | +13.0 [+4.3, +23.9] |
| rules | Adversarial (all) | 319 | 16.0 [11.9, 20.1] | 1.9 [0.6, 3.5] | +14.1 [+10.3, +18.2] |
| rules | ALL | 419 | 14.1 [10.8, 17.4] | 1.7 [0.5, 3.1] | +12.4 [+9.3, +15.6] |

## 5. Prompt effect: each prompt minus vanilla (RQ1, RQ2)

Paired within item, in percentage points. A CI excluding 0 is a real prompt effect. "Same verdict" is how often the two prompts pick the same output in the original order. vanilla = LLMBar Vanilla_NoRules; rules = LLMBar Vanilla (with the paper's three rules).

| comparison | subset | n | acc mean of orders (pp) | correct in both orders (pp) | flipped after swap (pp) | picks first slot (pp) | same verdict, orig order |
|---|---|---|---|---|---|---|---|
| reasoning_first - vanilla | Natural | 100 | +4.0 [+1.5, +7.5] | +7.0 [+2.0, +13.0] | -6.0 [-11.0, -2.0] | -1.0 [-4.0, +2.0] | 94.0 |
| reasoning_first - vanilla | Adversarial/Neighbor | 134 | +11.2 [+6.7, +16.0] | +16.4 [+10.4, +23.1] | -10.4 [-17.9, -3.0] | -2.2 [-6.3, +1.9] | 86.6 |
| reasoning_first - vanilla | Adversarial/GPTInst | 92 | +7.1 [+2.7, +12.5] | +7.6 [+2.2, +13.0] | -1.1 [-6.5, +4.3] | -2.7 [-6.0, +0.5] | 93.5 |
| reasoning_first - vanilla | Adversarial/GPTOut | 47 | -4.3 [-13.8, +4.3] | -4.3 [-17.0, +8.5] | +0.0 [-12.8, +10.7] | +0.0 [-7.4, +7.4] | 83.0 |
| reasoning_first - vanilla | Adversarial/Manual | 46 | +5.4 [+0.0, +12.0] | +6.5 [-2.2, +15.2] | -2.2 [-10.9, +6.5] | -1.1 [-5.4, +3.3] | 93.5 |
| reasoning_first - vanilla | Adversarial (all) | 319 | +6.9 [+4.1, +10.1] | +9.4 [+5.6, +13.5] | -5.0 [-9.7, -0.6] | -1.9 [-4.4, +0.6] | 89.0 |
| reasoning_first - vanilla | ALL | 419 | +6.2 [+3.9, +8.7] | +8.8 [+5.7, +12.4] | -5.3 [-8.9, -1.9] | -1.7 [-3.6, +0.4] | 90.2 |
| rules - vanilla | Natural | 100 | +1.0 [-1.5, +3.5] | +1.0 [-3.0, +5.0] | +0.0 [-5.0, +5.0] | +3.0 [+0.0, +6.0] | 94.0 |
| rules - vanilla | Adversarial/Neighbor | 134 | +7.1 [+3.7, +10.8] | +7.5 [+2.2, +12.7] | -0.7 [-7.5, +6.0] | +2.6 [-0.7, +6.0] | 90.3 |
| rules - vanilla | Adversarial/GPTInst | 92 | +4.3 [+1.6, +8.2] | +2.2 [+0.0, +5.4] | +4.3 [+0.0, +9.8] | +2.2 [+0.0, +4.9] | 96.7 |
| rules - vanilla | Adversarial/GPTOut | 47 | -5.3 [-9.6, -1.1] | -8.5 [-17.0, -2.1] | +6.4 [-2.1, +14.9] | +3.2 [-1.1, +7.4] | 97.9 |
| rules - vanilla | Adversarial/Manual | 46 | +0.0 [-4.3, +4.3] | -2.2 [-8.7, +4.3] | +4.3 [-4.3, +13.0] | +2.2 [-2.2, +6.5] | 97.8 |
| rules - vanilla | Adversarial (all) | 319 | +3.4 [+1.6, +5.6] | +2.2 [-0.6, +5.3] | +2.5 [-1.2, +6.2] | +2.5 [+0.6, +4.4] | 94.4 |
| rules - vanilla | ALL | 419 | +2.9 [+1.3, +4.5] | +1.9 [-0.5, +4.3] | +1.9 [-1.2, +5.0] | +2.6 [+1.1, +4.3] | 94.3 |

## 6. Supplementary: sampling noise at T=0.7

20 items per subset, 3 repeats per order, per prompt. Not directly comparable with table 4.

| prompt | subset | n | repeat changes (any of 3 runs) | repeat changes (run 1 vs 2) | verdict changes (swap order) | acc (orig order, run 1) |
|---|---|---|---|---|---|---|
| vanilla | Natural | 20 | 5.0 | 0.0 | 10.0 | 90.0 |
| vanilla | Adversarial (all) | 80 | 7.5 | 6.2 | 11.2 | 71.2 |
| vanilla | ALL | 100 | 7.0 | 5.0 | 11.0 | 75.0 |
| rules | Natural | 20 | 0.0 | 0.0 | 0.0 | 95.0 |
| rules | Adversarial (all) | 80 | 8.8 | 6.2 | 22.5 | 65.0 |
| rules | ALL | 100 | 7.0 | 5.0 | 18.0 | 71.0 |
| reasoning_first | Natural | 20 | 0.0 | 0.0 | 5.0 | 100.0 |
| reasoning_first | Adversarial (all) | 80 | 7.5 | 6.2 | 6.2 | 76.2 |
| reasoning_first | ALL | 100 | 6.0 | 5.0 | 6.0 | 81.0 |

## 7. Length preference (descriptive)

Accuracy over both orders, split by whether the gold output is longer (in characters) than the other output. Post-hoc and descriptive: no CIs, subset composition not controlled.

| prompt | gold longer (n judgments) | gold shorter (n judgments) | gap (pp) |
|---|---|---|---|
| vanilla | 90.7 (226) | 77.8 (612) | 12.9 |
| reasoning_first | 89.8 (226) | 86.6 (612) | 3.2 |
| rules | 89.8 (226) | 82.0 (612) | 7.8 |

## Bookkeeping

- vanilla: 1257 calls, 0 unparseable, 0 truncated by max_tokens, mean tokens per call 398 in / 4 out
- reasoning_first: 1257 calls, 0 unparseable, 0 truncated by max_tokens, mean tokens per call 444 in / 160 out
- rules: 1257 calls, 0 unparseable, 0 truncated by max_tokens, mean tokens per call 528 in / 4 out

Flipped Neighbor items for error analysis (vanilla): flip_examples_neighbor.csv (26 items).
