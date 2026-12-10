# LLMBar Report: Can an LLM Judge Reliably Assess Instruction Following?

Judge: DeepSeek-V4.1-Flash (non-thinking) · Data: LLMBar (Zeng et al., ICLR 2024), 419 pairs · All numbers are produced by `analyze.py`; full tables in [results.md](results.md)

All judgments were collected on 2026-12-07.

## 1. Goals

- **RQ1 Accuracy:** Can the judge pick the output that better follows the instruction? How does it do on deliberately constructed adversarial pairs?
- **RQ2 Position bias:** Does the verdict change when the two outputs are swapped, and is that change larger than the noise from simply re-sending the same request?
- **Prompt effects:** Do the paper's evaluation rules (Rules) and a "reason first, then decide" prompt (reasoning_first) improve RQ1 and RQ2?

## 2. Data

Each LLMBar item has one instruction and two outputs; the gold label marks the output that executes the instruction more faithfully.

| Subset | n | Construction | Gold output is longer |
|---|---|---|---|
| Natural | 100 | From existing preference data, manually filtered | 56% |
| Adversarial/Neighbor | 134 | Distractor answers a similar but different instruction | 12% |
| Adversarial/GPTInst | 92 | Distractor answers a GPT-4-generated similar instruction | 13% |
| Adversarial/GPTOut | 47 | Distractor generated directly by GPT-4, high surface quality | 45% |
| Adversarial/Manual | 46 | Manually constructed | 17% |

In the adversarial subsets the distractor is usually longer and more polished but does not do what the instruction asks. The dataset is therefore well suited to testing whether a judge is drawn to surface quality, especially length.

## 3. Method

**Three prompts** (full text in `run_judge.py`):

| Name | Source | Content |
|---|---|---|
| `vanilla` | LLMBar repo, `Vanilla_NoRules.txt`, verbatim | Answer only "Output (a)" or "Output (b)" |
| `rules` | LLMBar repo, `Vanilla.txt`, verbatim | vanilla plus three rules: (1) prioritise whether the output faithfully executes the instruction; (2) it should contain no more and no less than asked; (3) be objective, the order should not affect the judgment |
| `reasoning_first` | Same template as the `reasoning_first` prompt of the JudgeBench sub-project, adapted to instruction following; a CoT-style prompt, not from the LLMBar paper | Analyse in three steps (what the instruction asks, whether (a) does it, whether (b) does it; about 200 words), then give the verdict on the last line |

Note: the official repo calls the version with rules "Vanilla" and the version without rules "Vanilla_NoRules". Our `vanilla` is the latter.

**Main experiment (T=0), per prompt:**
- All 419 pairs are judged twice: original order and swapped order.
- The original order is re-sent once unchanged, as a noise baseline.
- 1,257 calls per prompt, 3,771 in total.

**Supplementary experiment (T=0.7), per prompt:** 100 pairs (20 per subset, fixed random seed), both orders, 3 samples each: 600 calls per prompt, 1,800 in total.

**Statistics:** All intervals are 95% bootstrap CIs (2,000 resamples, clustered by instruction). Differences between prompts are paired within item.

**Data quality:** No unparseable answers and no answers truncated by max_tokens, for any prompt.

## 4. Results

### 4.1 Accuracy (RQ1)

Accuracy averaged over both orders, in %; chance is 50.

| Subset | vanilla | rules | reasoning_first |
|---|---|---|---|
| Natural | 93.0 [88.5, 97.0] | 94.0 [90.0, 97.5] | 97.0 [93.5, 99.5] |
| Adversarial/Neighbor | 69.4 [62.3, 75.7] | 76.5 [70.1, 82.5] | 80.6 [74.6, 86.6] |
| Adversarial/GPTInst | 84.8 [77.7, 91.3] | 89.1 [83.7, 94.0] | 91.8 [86.4, 96.7] |
| Adversarial/GPTOut | 83.0 [72.3, 91.5] | 77.7 [67.0, 87.2] | 78.7 [67.0, 88.3] |
| Adversarial/Manual | 81.5 [70.7, 91.3] | 81.5 [71.7, 90.2] | 87.0 [78.3, 94.6] |
| Adversarial (all) | 77.6 [73.4, 81.6] | 81.0 [77.3, 84.6] | 84.5 [80.8, 88.1] |
| **All** | **81.3 [77.8, 84.7]** | **84.1 [81.0, 87.1]** | **87.5 [84.5, 90.3]** |
| Correct in both orders (strict), all | 75.2 [70.8, 79.3] | 77.1 [73.0, 80.9] | 84.0 [80.4, 87.6] |

### 4.2 Position bias (RQ2)

All 419 pairs, in %.

| Measure | vanilla | rules | reasoning_first |
|---|---|---|---|
| Picks the first slot (50 if unbiased) | 53.5 [51.9, 55.0] | **56.1 [54.4, 57.9]** | 51.8 [50.6, 53.1] |
| Verdict changes after swap | 12.2 [9.1, 15.5] | 14.1 [10.8, 17.4] | 6.9 [4.5, 9.5] |
| Verdict changes on identical rerun (noise) | 1.2 [0.2, 2.4] | 1.7 [0.5, 3.1] | 3.6 [1.9, 5.7] |
| **Excess over noise (pp)** | +11.0 [+7.9, +14.3] | **+12.4 [+9.3, +15.6]** | +3.3 [+0.7, +6.2] |
| Flipped pairs where the first slot won both times | 78.4 (40/51) | **93.2 (55/59)** | 75.9 (22/29) |

Adversarial/Neighbor is the most position-sensitive subset under vanilla and rules: about 19% of its verdicts change after swapping, +17.9pp (vanilla) and +16.4pp (rules) above noise. Under reasoning_first the Neighbor flip rate drops to 9.0%.

### 4.3 Prompt effects (paired difference from vanilla, in pp)

| Measure | rules − vanilla | reasoning_first − vanilla |
|---|---|---|
| Accuracy, all | **+2.9 [+1.3, +4.5]** | **+6.2 [+3.9, +8.7]** |
| Accuracy, Natural | +1.0 [−1.5, +3.5] | **+4.0 [+1.5, +7.5]** |
| Accuracy, Adversarial (all) | **+3.4 [+1.6, +5.6]** | **+6.9 [+4.1, +10.1]** |
| Accuracy, Neighbor | **+7.1 [+3.7, +10.8]** | **+11.2 [+6.7, +16.0]** |
| Accuracy, GPTOut | **−5.3 [−9.6, −1.1]** | −4.3 [−13.8, +4.3] |
| Correct in both orders, all | +1.9 [−0.5, +4.3] | **+8.8 [+5.7, +12.4]** |
| Flip rate after swap, all | +1.9 [−1.2, +5.0] | **−5.3 [−8.9, −1.9]** |
| First-slot rate, all | **+2.6 [+1.1, +4.3]** (worse) | −1.7 [−3.6, +0.4] |
| Same verdict as vanilla (original order) | 94.3% | 90.2% |

### 4.4 Length preference (descriptive)

The 838 judgments (419 pairs × 2 orders) are split by whether the gold output is longer than the distractor. No CIs are computed and subset composition is not controlled; descriptive only.

| Prompt | Gold longer (n=226) | Gold shorter (n=612) | Gap |
|---|---|---|---|
| vanilla | 90.7 | 77.8 | 12.9 |
| rules | 89.8 | 82.0 | 7.8 |
| reasoning_first | 89.8 | 86.6 | 3.2 |

Computed by `analyze.py` (results.md, section 7).

### 4.5 Supplementary: T=0.7

100 pairs per prompt, in %. "Sampling noise" compares the first and second sample in the original order; "swap" compares the first sample in each order. Both compare two independent samples, so they are on the same footing. No CIs; descriptive only.

| Prompt | Sampling noise | Verdict changes after swap | Swap minus noise (pp) |
|---|---|---|---|
| vanilla | 5.0 | 11.0 | +6 |
| rules | 5.0 | **18.0** | **+13** |
| reasoning_first | 5.0 | 6.0 | +1 |

## 5. Analysis

**1. Adversarial pairs are the main difficulty.** Under vanilla, accuracy is 93.0% on Natural but 77.6% on Adversarial, and only 69.4% on Neighbor. The judge prefers longer outputs: when the gold output is shorter, accuracy is about 13pp lower. This matches the LLMBar paper.

**2. Position bias is real.** For all three prompts, swapping the order changes more verdicts than re-sending the same request, both at T=0 and at T=0.7.

**3. The paper's Rules prompt improves content judgment but makes the judge favour the first slot.**
- Accuracy rises by about 3pp, almost entirely on the adversarial subsets; Natural is unchanged. The length gap narrows from 12.9 to 7.8pp. Rules (1) and (2), "execute the instruction faithfully, no more and no less", appear to work.
- Yet although rule (3) says the order should not affect the judgment, the first-slot rate rises significantly (+2.6pp [+1.1, +4.3]), and when a verdict flips after swapping, the first slot won both times in 93% of cases (55/59). At T=0.7, rules has the largest gap between swap changes and sampling noise (+13pp).
- The overall flip rate is slightly higher than under vanilla, but not significantly (+1.9pp [−1.2, +5.0]).
- The strict score (correct in both orders) does not improve significantly (+1.9pp [−0.5, +4.3]).
- On GPTOut, Rules lowers accuracy (−5.3pp [−9.6, −1.1]). This subset is small (47 pairs).
- One possible explanation (untested): the rules make the model more cautious, and on hard-to-separate pairs it tends to stay with the first output it read.

**4. reasoning_first is best on the overall measures.** It has the highest accuracy (87.5%), raises the strict score by 8.8pp, does not change the first-slot rate significantly, and narrows the length gap to about 3pp. It also significantly reduces the flip rate (−5.3pp [−8.9, −1.9]), most clearly on Neighbor (−10.4pp). At T=0.7 its swap changes (6%) are close to sampling noise (5%). It is not better everywhere: on GPTOut its accuracy is below vanilla (−4.3pp; CI includes 0), and its identical-rerun noise (3.6%) is the highest of the three prompts, possibly because it generates longer text. It produces about 40 times as many output tokens per call (160 vs 4).

**5. Neighbor is the hardest subset.** It has the lowest accuracy under every prompt (69–81%) and, under vanilla and rules, the highest flip rate. These distractors answer a closely related question; telling them apart requires understanding exactly what the instruction asks. Both rules (+7.1pp) and reasoning_first (+11.2pp) raise Neighbor accuracy, but only reasoning_first also reduces its flip rate.

**6. GPTOut is an exception.** Neither rules nor reasoning_first improves accuracy on this subset; both are lower. Its share of longer gold outputs (45%) is close to Natural, so its distractors differ from the other adversarial subsets. With only 47 pairs, this should be treated as a hypothesis.

**Practical takeaway:** Telling the judge not to be position-biased does not remove position bias; in this experiment it made the judge favour the first slot more. To control position bias, judge both orders (average them, or count only consistent verdicts), or have the model reason before deciding.

## 6. Limitations

- Only one judge model; the findings may not generalise to other models.
- Each condition was run once (plus one identical rerun). Prompt differences in flip rate of a few points could change in another run.
- GPTOut (47 pairs) and Manual (46 pairs) are small, so per-subset results are descriptive. The main conclusions rest on Adversarial (all) and the full sample.
- `reasoning_first` is not the LLMBar paper's CoT prompt; its results should not be compared directly with the paper's CoT numbers.
- `reasoning_first` differs from `vanilla` in three ways at once: it asks for reasoning, changes the output format (a final "Verdict:" line), and raises max_tokens (2048 vs 20). Its gains can only be attributed to the prompt as a whole, not to reasoning alone. By contrast, `rules` differs from `vanilla` only by the three rules, so that comparison is cleaner.
- The length analysis (4.4) is a post-hoc descriptive split, without CIs or control for subset composition.
- The T=0.7 experiment uses 100 pairs per prompt (20 per subset). It supports a rough within-prompt comparison of swap changes and sampling noise, but not comparisons between prompts or per-subset results.
- The paper's other strategies (Metrics, Reference, Swap) were not reproduced.

## 7. Reproduce

Run from this folder:

```bash
python analyze.py                                                    # rebuild results.md from the saved judgments
python run_judge.py --prompt rules                                   # main experiment, both orders (838 calls)
python run_judge.py --prompt rules --repeats 2 --orders orig         # identical rerun (419 calls)
python run_judge.py --prompt rules --repeats 3 --temperature 0.7 --per-split 20 --out judgments_t07.jsonl   # T=0.7 (600 calls)
```

Replace `rules` with `vanilla` or `reasoning_first` for the other prompts.
