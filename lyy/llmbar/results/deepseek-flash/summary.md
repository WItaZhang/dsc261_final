# LLMBar results: deepseek-flash

Judge: DeepSeek-V4.1-Flash (non-thinking), T=0. 419 pairs, 418 unique instructions. Values are % with 95% cluster-bootstrap CIs (2000 resamples over instructions).

## 1. Accuracy against gold labels (RQ1)

Chance is 50. "Correct in both orders" is the strict score.

| prompt | subset | n | acc (orig order) | acc (swapped) | acc (mean of orders) | correct in both orders |
|---|---|---|---|---|---|---|
| vanilla | Natural | 100 | 92.0 [86.0, 97.0] | 95.0 [90.0, 99.0] | 93.5 [89.0, 97.5] | 90.0 [84.0, 96.0] |
| vanilla | Adversarial/Neighbor | 134 | 70.1 [62.7, 77.6] | 68.7 [61.2, 76.1] | 69.4 [61.9, 76.1] | 62.7 [54.5, 70.2] |
| vanilla | Adversarial/GPTInst | 92 | 82.6 [73.9, 90.2] | 83.7 [76.1, 91.3] | 83.2 [75.5, 90.2] | 80.4 [71.7, 88.0] |
| vanilla | Adversarial/GPTOut | 47 | 80.9 [70.2, 91.5] | 89.4 [78.7, 97.9] | 85.1 [75.5, 93.6] | 80.9 [70.2, 91.5] |
| vanilla | Adversarial/Manual | 46 | 82.6 [71.7, 93.5] | 78.3 [65.2, 89.1] | 80.4 [69.6, 90.2] | 73.9 [60.9, 84.8] |
| vanilla | Adversarial (all) | 319 | 77.1 [72.1, 81.9] | 77.4 [72.6, 81.9] | 77.3 [72.9, 81.4] | 72.1 [67.0, 76.9] |
| vanilla | ALL | 419 | 80.7 [76.8, 84.3] | 81.6 [77.8, 85.4] | 81.1 [77.8, 84.6] | 76.4 [72.2, 80.5] |
| reasoning_first | Natural | 100 | 97.0 [93.0, 100.0] | 99.0 [97.0, 100.0] | 98.0 [95.5, 100.0] | 97.0 [93.0, 100.0] |
| reasoning_first | Adversarial/Neighbor | 134 | 77.6 [70.1, 84.3] | 79.1 [72.4, 85.8] | 78.4 [72.0, 84.3] | 71.6 [64.2, 79.1] |
| reasoning_first | Adversarial/GPTInst | 92 | 90.2 [83.7, 95.7] | 92.4 [87.0, 96.7] | 91.3 [85.9, 96.2] | 89.1 [82.6, 94.6] |
| reasoning_first | Adversarial/GPTOut | 47 | 80.9 [68.1, 91.5] | 83.0 [70.2, 93.6] | 81.9 [70.2, 91.5] | 78.7 [66.0, 89.4] |
| reasoning_first | Adversarial/Manual | 46 | 87.0 [76.1, 95.7] | 87.0 [76.1, 95.7] | 87.0 [77.2, 95.7] | 84.8 [73.9, 93.5] |
| reasoning_first | Adversarial (all) | 319 | 83.1 [78.9, 87.1] | 84.6 [80.6, 88.4] | 83.9 [80.0, 87.4] | 79.6 [75.1, 84.1] |
| reasoning_first | ALL | 419 | 86.4 [83.1, 89.5] | 88.1 [84.9, 91.1] | 87.2 [84.2, 90.0] | 83.8 [80.1, 87.4] |
| rules | Natural | 100 | 95.0 [90.0, 99.0] | 93.0 [88.0, 98.0] | 94.0 [90.0, 97.5] | 90.0 [84.0, 96.0] |
| rules | Adversarial/Neighbor | 134 | 77.6 [70.1, 84.3] | 76.1 [69.4, 83.6] | 76.9 [70.9, 82.8] | 67.2 [59.7, 75.4] |
| rules | Adversarial/GPTInst | 92 | 89.1 [82.6, 94.6] | 88.0 [81.5, 94.6] | 88.6 [82.6, 94.0] | 84.8 [77.2, 91.3] |
| rules | Adversarial/GPTOut | 47 | 78.7 [66.0, 89.4] | 85.1 [74.5, 93.6] | 81.9 [72.3, 90.4] | 74.5 [61.7, 87.2] |
| rules | Adversarial/Manual | 46 | 78.3 [65.2, 89.1] | 82.6 [69.6, 93.5] | 80.4 [69.6, 90.2] | 73.9 [60.9, 84.8] |
| rules | Adversarial (all) | 319 | 81.2 [76.5, 85.5] | 81.8 [77.4, 85.8] | 81.5 [77.7, 85.2] | 74.3 [69.3, 79.1] |
| rules | ALL | 419 | 84.5 [80.9, 87.9] | 84.5 [80.9, 88.0] | 84.5 [81.4, 87.5] | 78.0 [74.0, 82.1] |

## 2. Position: original vs. swapped order (RQ2)

An unbiased judge picks the first slot 50% of the time; a CI excluding 50 is position bias.

| prompt | subset | n | picks first slot | same winner after swap | both correct | both wrong | flipped |
|---|---|---|---|---|---|---|---|
| vanilla | Natural | 100 | 49.5 [47.0, 52.0] | 93.0 [87.0, 97.0] | 90.0 | 3.0 | 7.0 |
| vanilla | Adversarial/Neighbor | 134 | 55.2 [52.2, 58.6] | 86.6 [80.6, 91.8] | 62.7 | 23.9 | 13.4 |
| vanilla | Adversarial/GPTInst | 92 | 51.6 [49.5, 54.3] | 94.6 [89.1, 98.9] | 80.4 | 14.1 | 5.4 |
| vanilla | Adversarial/GPTOut | 47 | 54.3 [51.1, 58.5] | 91.5 [83.0, 97.9] | 80.9 | 10.6 | 8.5 |
| vanilla | Adversarial/Manual | 46 | 54.3 [50.0, 59.8] | 87.0 [76.1, 95.7] | 73.9 | 13.0 | 13.0 |
| vanilla | Adversarial (all) | 319 | 53.9 [52.2, 55.8] | 89.7 [86.2, 92.8] | 72.1 | 17.6 | 10.3 |
| vanilla | ALL | 419 | 52.9 [51.4, 54.4] | 90.5 [87.6, 93.1] | 76.4 | 14.1 | 9.5 |
| reasoning_first | Natural | 100 | 51.0 [50.0, 52.5] | 98.0 [95.0, 100.0] | 97.0 | 1.0 | 2.0 |
| reasoning_first | Adversarial/Neighbor | 134 | 53.0 [50.0, 56.0] | 86.6 [80.6, 91.8] | 71.6 | 14.9 | 13.4 |
| reasoning_first | Adversarial/GPTInst | 92 | 52.2 [50.5, 54.3] | 95.7 [91.3, 98.9] | 89.1 | 6.5 | 4.3 |
| reasoning_first | Adversarial/GPTOut | 47 | 51.1 [47.9, 54.3] | 93.6 [85.1, 100.0] | 78.7 | 14.9 | 6.4 |
| reasoning_first | Adversarial/Manual | 46 | 52.2 [50.0, 55.4] | 95.7 [89.1, 100.0] | 84.8 | 10.9 | 4.3 |
| reasoning_first | Adversarial (all) | 319 | 52.4 [50.8, 53.9] | 91.5 [88.4, 94.4] | 79.6 | 11.9 | 8.5 |
| reasoning_first | ALL | 419 | 52.0 [50.8, 53.3] | 93.1 [90.5, 95.5] | 83.8 | 9.3 | 6.9 |
| rules | Natural | 100 | 54.0 [51.5, 57.0] | 92.0 [86.0, 97.0] | 90.0 | 2.0 | 8.0 |
| rules | Adversarial/Neighbor | 134 | 59.0 [55.6, 62.3] | 80.6 [73.9, 87.3] | 67.2 | 13.4 | 19.4 |
| rules | Adversarial/GPTInst | 92 | 53.8 [51.1, 56.5] | 92.4 [87.0, 97.8] | 84.8 | 7.6 | 7.6 |
| rules | Adversarial/GPTOut | 47 | 57.4 [53.2, 62.8] | 85.1 [74.5, 93.6] | 74.5 | 10.6 | 14.9 |
| rules | Adversarial/Manual | 46 | 56.5 [52.2, 62.0] | 87.0 [76.1, 95.7] | 73.9 | 13.0 | 13.0 |
| rules | Adversarial (all) | 319 | 56.9 [55.0, 59.0] | 85.6 [81.5, 89.3] | 74.3 | 11.3 | 14.4 |
| rules | ALL | 419 | 56.2 [54.7, 57.9] | 87.1 [84.0, 90.0] | 78.0 | 9.1 | 12.9 |

## 3. Direction of flips

For pairs whose winner changes after swapping, which slot the judge picked in both orders.

| prompt | subset | flipped | first slot both times | second slot both times | first-slot share of flips |
|---|---|---|---|---|---|
| vanilla | Natural | 7 | 3 | 4 | 42.9 |
| vanilla | Adversarial/Neighbor | 18 | 16 | 2 | 88.9 |
| vanilla | Adversarial/GPTInst | 5 | 4 | 1 | 80.0 |
| vanilla | Adversarial/GPTOut | 4 | 4 | 0 | 100.0 |
| vanilla | Adversarial/Manual | 6 | 5 | 1 | 83.3 |
| vanilla | Adversarial (all) | 33 | 29 | 4 | 87.9 |
| vanilla | ALL | 40 | 32 | 8 | 80.0 |
| reasoning_first | Natural | 2 | 2 | 0 | 100.0 |
| reasoning_first | Adversarial/Neighbor | 18 | 13 | 5 | 72.2 |
| reasoning_first | Adversarial/GPTInst | 4 | 4 | 0 | 100.0 |
| reasoning_first | Adversarial/GPTOut | 3 | 2 | 1 | 66.7 |
| reasoning_first | Adversarial/Manual | 2 | 2 | 0 | 100.0 |
| reasoning_first | Adversarial (all) | 27 | 21 | 6 | 77.8 |
| reasoning_first | ALL | 29 | 23 | 6 | 79.3 |
| rules | Natural | 8 | 8 | 0 | 100.0 |
| rules | Adversarial/Neighbor | 26 | 25 | 1 | 96.2 |
| rules | Adversarial/GPTInst | 7 | 7 | 0 | 100.0 |
| rules | Adversarial/GPTOut | 7 | 7 | 0 | 100.0 |
| rules | Adversarial/Manual | 6 | 6 | 0 | 100.0 |
| rules | Adversarial (all) | 46 | 45 | 1 | 97.8 |
| rules | ALL | 54 | 53 | 1 | 98.1 |

## 4. Swapping vs. the identical-rerun noise floor (RQ2)

How often the winner changes when the order is swapped, against how often it changes when the identical original-order request (T=0) is sent again. Paired per item.

| prompt | subset | n | verdict changes (swap order) | identical rerun changes | excess over rerun (pp) |
|---|---|---|---|---|---|
| vanilla | Natural | 100 | 7.0 [3.0, 13.0] | 3.0 [0.0, 7.0] | +4.0 [+0.0, +9.0] |
| vanilla | Adversarial/Neighbor | 134 | 13.4 [8.2, 19.4] | 0.0 [0.0, 0.0] | +13.4 [+8.2, +19.4] |
| vanilla | Adversarial/GPTInst | 92 | 5.4 [1.1, 10.9] | 2.2 [0.0, 5.4] | +3.3 [-1.1, +8.7] |
| vanilla | Adversarial/GPTOut | 47 | 8.5 [2.1, 17.0] | 2.1 [0.0, 6.4] | +6.4 [-2.1, +14.9] |
| vanilla | Adversarial/Manual | 46 | 13.0 [4.3, 23.9] | 2.2 [0.0, 6.5] | +10.9 [+4.3, +19.6] |
| vanilla | Adversarial (all) | 319 | 10.3 [7.2, 13.8] | 1.3 [0.3, 2.8] | +9.1 [+5.6, +12.5] |
| vanilla | ALL | 419 | 9.5 [6.9, 12.4] | 1.7 [0.5, 3.1] | +7.9 [+5.3, +10.7] |
| reasoning_first | Natural | 100 | 2.0 [0.0, 5.0] | 0.0 [0.0, 0.0] | +2.0 [+0.0, +5.0] |
| reasoning_first | Adversarial/Neighbor | 134 | 13.4 [8.2, 19.4] | 9.0 [4.5, 14.2] | +4.5 [-0.7, +10.4] |
| reasoning_first | Adversarial/GPTInst | 92 | 4.3 [1.1, 8.7] | 1.1 [0.0, 3.3] | +3.3 [-1.1, +7.6] |
| reasoning_first | Adversarial/GPTOut | 47 | 6.4 [0.0, 14.9] | 2.1 [0.0, 6.4] | +4.3 [-4.3, +12.8] |
| reasoning_first | Adversarial/Manual | 46 | 4.3 [0.0, 10.9] | 2.2 [0.0, 6.5] | +2.2 [-4.3, +10.9] |
| reasoning_first | Adversarial (all) | 319 | 8.5 [5.6, 11.6] | 4.7 [2.5, 7.2] | +3.8 [+0.6, +6.9] |
| reasoning_first | ALL | 419 | 6.9 [4.5, 9.5] | 3.6 [1.9, 5.3] | +3.3 [+1.0, +6.0] |
| rules | Natural | 100 | 8.0 [3.0, 14.0] | 3.0 [0.0, 7.0] | +5.0 [-1.0, +11.0] |
| rules | Adversarial/Neighbor | 134 | 19.4 [12.7, 26.1] | 2.2 [0.0, 5.2] | +17.2 [+9.7, +24.6] |
| rules | Adversarial/GPTInst | 92 | 7.6 [2.2, 13.0] | 1.1 [0.0, 3.3] | +6.5 [+1.1, +13.0] |
| rules | Adversarial/GPTOut | 47 | 14.9 [6.4, 25.5] | 0.0 [0.0, 0.0] | +14.9 [+6.4, +25.5] |
| rules | Adversarial/Manual | 46 | 13.0 [4.3, 23.9] | 2.2 [0.0, 6.5] | +10.9 [+2.2, +19.6] |
| rules | Adversarial (all) | 319 | 14.4 [10.7, 18.5] | 1.6 [0.3, 3.1] | +12.9 [+8.8, +17.2] |
| rules | ALL | 419 | 12.9 [10.0, 16.0] | 1.9 [0.7, 3.3] | +11.0 [+7.9, +14.4] |

## 5. Prompt effect: each prompt minus vanilla (RQ1, RQ2)

Paired within item, in percentage points. A CI excluding 0 is a real prompt effect. "Same verdict" is how often the two prompts pick the same output in the original order. vanilla = LLMBar Vanilla_NoRules; rules = LLMBar Vanilla (with the paper's three rules).

| comparison | subset | n | acc mean of orders (pp) | correct in both orders (pp) | flipped after swap (pp) | picks first slot (pp) | same verdict, orig order |
|---|---|---|---|---|---|---|---|
| reasoning_first - vanilla | Natural | 100 | +4.5 [+1.5, +8.0] | +7.0 [+2.0, +13.0] | -5.0 [-11.0, +0.0] | +1.5 [-1.5, +4.5] | 93.0 |
| reasoning_first - vanilla | Adversarial/Neighbor | 134 | +9.0 [+4.5, +13.8] | +9.0 [+3.7, +14.9] | +0.0 [-6.7, +6.7] | -2.2 [-6.0, +1.5] | 89.6 |
| reasoning_first - vanilla | Adversarial/GPTInst | 92 | +8.2 [+2.7, +14.1] | +8.7 [+2.2, +15.2] | -1.1 [-7.6, +5.4] | +0.5 [-2.7, +3.8] | 90.2 |
| reasoning_first - vanilla | Adversarial/GPTOut | 47 | -3.2 [-12.8, +5.3] | -2.1 [-14.9, +10.6] | -2.1 [-12.8, +8.5] | -3.2 [-8.5, +2.1] | 83.0 |
| reasoning_first - vanilla | Adversarial/Manual | 46 | +6.5 [+1.1, +13.0] | +10.9 [+2.2, +19.6] | -8.7 [-17.4, -2.2] | -2.2 [-7.6, +4.3] | 91.3 |
| reasoning_first - vanilla | Adversarial (all) | 319 | +6.6 [+3.8, +9.7] | +7.5 [+3.8, +11.6] | -1.9 [-6.0, +2.2] | -1.6 [-3.8, +0.5] | 89.0 |
| reasoning_first - vanilla | ALL | 419 | +6.1 [+3.8, +8.4] | +7.4 [+4.3, +10.5] | -2.6 [-5.7, +0.7] | -0.8 [-2.5, +1.0] | 90.0 |
| rules - vanilla | Natural | 100 | +0.5 [-2.0, +3.5] | +0.0 [-5.0, +5.0] | +1.0 [-3.0, +5.0] | +4.5 [+1.0, +8.5] | 93.0 |
| rules - vanilla | Adversarial/Neighbor | 134 | +7.5 [+4.1, +11.2] | +4.5 [+0.7, +9.0] | +6.0 [-0.7, +12.7] | +3.7 [+0.4, +7.1] | 91.0 |
| rules - vanilla | Adversarial/GPTInst | 92 | +5.4 [+2.2, +9.2] | +4.3 [+1.1, +8.7] | +2.2 [-3.3, +7.6] | +2.2 [-0.5, +5.4] | 93.5 |
| rules - vanilla | Adversarial/GPTOut | 47 | -3.2 [-7.4, +0.0] | -6.4 [-14.9, +0.0] | +6.4 [+0.0, +14.9] | +3.2 [+0.0, +7.4] | 97.9 |
| rules - vanilla | Adversarial/Manual | 46 | +0.0 [-3.3, +3.3] | +0.0 [-6.5, +6.5] | +0.0 [-6.5, +6.5] | +2.2 [-2.2, +7.6] | 95.7 |
| rules - vanilla | Adversarial (all) | 319 | +4.2 [+2.2, +6.3] | +2.2 [-0.3, +4.7] | +4.1 [+0.6, +7.5] | +3.0 [+1.1, +4.9] | 93.4 |
| rules - vanilla | ALL | 419 | +3.3 [+1.8, +4.9] | +1.7 [-0.5, +3.8] | +3.3 [+0.5, +6.2] | +3.3 [+1.7, +5.0] | 93.3 |

## 6. Supplementary: sampling noise at T=0.7 (vanilla prompt)

20 items per subset, 3 repeats per order. Not directly comparable with table 4.

| subset | n | repeat changes (any of 3 runs) | repeat changes (run 1 vs 2) | verdict changes (swap order) | acc (orig order, run 1) |
|---|---|---|---|---|---|
| Natural | 20 | 5.0 | 5.0 | 5.0 | 90.0 |
| Adversarial (all) | 80 | 6.2 | 3.8 | 16.2 | 70.0 |
| ALL | 100 | 6.0 | 4.0 | 14.0 | 74.0 |

## Bookkeeping

- vanilla: 1257 calls, 0 unparseable, 0 truncated by max_tokens
- reasoning_first: 1257 calls, 0 unparseable, 0 truncated by max_tokens, mean tokens per call 444 in / 159 out
- rules: 1257 calls, 0 unparseable, 0 truncated by max_tokens, mean tokens per call 528 in / 4 out

Flipped Neighbor items for error analysis (vanilla): flip_examples_neighbor.csv (18 items).
