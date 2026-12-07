# LLMBar Report: Can an LLM Judge Reliably Assess Instruction Following?

Judge: DeepSeek-V4.1-Flash (non-thinking), T=0 · Data: LLMBar (Zeng et al., ICLR 2024), 419 pairs · All numbers are produced by `analyze.py`; full tables in [results.md](results.md)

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

**Three prompts** (full text in `run_judge.py`; the settings of every run are logged in `config.json`):

| Name | Source | Content |
|---|---|---|
| `vanilla` | LLMBar repo, `Vanilla_NoRules.txt`, verbatim | Answer only "Output (a)" or "Output (b)" |
| `rules` | LLMBar repo, `Vanilla.txt`, verbatim | vanilla plus three rules: (1) prioritise whether the output faithfully executes the instruction; (2) it should contain no more and no less than asked; (3) be objective, the order should not affect the judgment |
| `reasoning_first` | Our own CoT-style design, not from the paper | Analyse in three steps (what the instruction asks, whether (a) does it, whether (b) does it; about 200 words), then give the verdict on the last line |

Note: the official repo calls the version with rules "Vanilla" and the version without rules "Vanilla_NoRules". Our `vanilla` is the latter.

**Design:**
- For each prompt, all 419 pairs are judged twice: original order and swapped order.
- The original order is re-sent once unchanged, as a noise baseline.
- 1,257 calls per prompt, 3,771 in total. A supplementary run at T=0.7 covers 100 pairs × 2 orders × 3 repeats.

**Statistics:** All intervals are 95% bootstrap CIs (2,000 resamples, clustered by instruction). Differences between prompts are paired within item.

**Data quality:** No unparseable answers and no answers truncated by max_tokens, for any prompt.

## 4. Results

### 4.1 Accuracy (RQ1)

Accuracy averaged over both orders, in %; chance is 50.

| Subset | vanilla | rules | reasoning_first |
|---|---|---|---|
| Natural | 93.5 [89.0, 97.5] | 94.0 [90.0, 97.5] | 98.0 [95.5, 100.0] |
| Adversarial/Neighbor | 69.4 [61.9, 76.1] | 76.9 [70.9, 82.8] | 78.4 [72.0, 84.3] |
| Adversarial/GPTInst | 83.2 [75.5, 90.2] | 88.6 [82.6, 94.0] | 91.3 [85.9, 96.2] |
| Adversarial/GPTOut | 85.1 [75.5, 93.6] | 81.9 [72.3, 90.4] | 81.9 [70.2, 91.5] |
| Adversarial/Manual | 80.4 [69.6, 90.2] | 80.4 [69.6, 90.2] | 87.0 [77.2, 95.7] |
| Adversarial (all) | 77.3 [72.9, 81.4] | 81.5 [77.7, 85.2] | 83.9 [80.0, 87.4] |
| **All** | **81.1 [77.8, 84.6]** | **84.5 [81.4, 87.5]** | **87.2 [84.2, 90.0]** |
| Correct in both orders (strict), all | 76.4 [72.2, 80.5] | 78.0 [74.0, 82.1] | 83.8 [80.1, 87.4] |

### 4.2 Position bias (RQ2)

All 419 pairs, in %.

| Measure | vanilla | rules | reasoning_first |
|---|---|---|---|
| Picks the first slot (50 if unbiased) | 52.9 [51.4, 54.4] | **56.2 [54.7, 57.9]** | 52.0 [50.8, 53.3] |
| Verdict changes after swap | 9.5 [6.9, 12.4] | 12.9 [10.0, 16.0] | 6.9 [4.5, 9.5] |
| Verdict changes on identical rerun (noise) | 1.7 [0.5, 3.1] | 1.9 [0.7, 3.3] | 3.6 [1.9, 5.3] |
| **Excess over noise (pp)** | +7.9 [+5.3, +10.7] | **+11.0 [+7.9, +14.4]** | +3.3 [+1.0, +6.0] |
| Flipped pairs where the first slot won both times | 80.0 (32/40) | **98.1 (53/54)** | 79.3 (23/29) |

Adversarial/Neighbor is the most position-sensitive subset. Under rules, 19.4% of its verdicts change after swapping, +17.2pp [+9.7, +24.6] above noise.

### 4.3 Prompt effects (paired difference from vanilla, in pp)

| Measure | rules − vanilla | reasoning_first − vanilla |
|---|---|---|
| Accuracy, all | **+3.3 [+1.8, +4.9]** | **+6.1 [+3.8, +8.4]** |
| Accuracy, Natural | +0.5 [−2.0, +3.5] | +4.5 [+1.5, +8.0] |
| Accuracy, Adversarial (all) | **+4.2 [+2.2, +6.3]** | **+6.6 [+3.8, +9.7]** |
| Accuracy, Neighbor | +7.5 [+4.1, +11.2] | +9.0 [+4.5, +13.8] |
| Correct in both orders, all | +1.7 [−0.5, +3.8] | **+7.4 [+4.3, +10.5]** |
| Flip rate after swap, all | **+3.3 [+0.5, +6.2]** (worse) | −2.6 [−5.7, +0.7] |
| First-slot rate, all | **+3.3 [+1.7, +5.0]** (worse) | −0.8 [−2.5, +1.0] |
| Same verdict as vanilla (original order) | 93.3% | 90.0% |

### 4.4 Length preference (descriptive)

The 838 judgments (419 pairs × 2 orders) are split by whether the gold output is longer than the distractor. No CIs are computed and subset composition is not controlled; descriptive only.

| Prompt | Gold longer (n=226) | Gold shorter (n=612) | Gap |
|---|---|---|---|
| vanilla | 91.2 | 77.5 | 13.7 |
| rules | 92.0 | 81.7 | 10.3 |
| reasoning_first | 90.7 | 85.9 | 4.8 |

### 4.5 Cost

Mean tokens per call:

| Prompt | Input | Output |
|---|---|---|
| rules | 528 | 4 |
| reasoning_first | 444 | 159 |

Token usage was not recorded for the early vanilla runs.

## 5. Analysis

**1. Adversarial pairs are the main difficulty.** Under vanilla, accuracy is 93.5% on Natural but 77.3% on Adversarial, and only 69.4% on Neighbor. The judge clearly prefers longer outputs: when the gold output is shorter, accuracy is about 14pp lower. This matches the LLMBar paper.

**2. The paper's Rules prompt improves content judgment but increases position bias.**
- Accuracy rises by 3.3pp, almost entirely on the adversarial subsets (+4.2pp; Natural is unchanged), and the length preference weakens. Rules (1) and (2), "execute the instruction faithfully, no more and no less", appear to work.
- Yet although rule (3) says the order should not affect the judgment, the first-slot rate rises from 52.9% to 56.2% and more verdicts flip after swapping (excess over noise rises from +7.9pp to +11.0pp). In 53 of the 54 flipped pairs the first slot won both times. The identical-rerun change rate is only 1.9%, so this is a systematic first-slot preference, not random variation.
- The two effects partly cancel: the strict score (correct in both orders) rises by only 1.7pp, with a CI that includes 0.
- One possible explanation (untested): the rules make the model more cautious, and on hard-to-separate pairs it tends to stay with the first output it read.

**3. reasoning_first is best on the overall measures.** It has the highest accuracy (87.2%), raises the strict score by 7.4pp, shows no significant change in first-slot rate relative to vanilla, reduces the excess flip rate to +3.3pp, and narrows the length gap to about 5pp. It is not better everywhere: on GPTOut its accuracy (81.9%) is below vanilla (85.1%; the difference CI includes 0), and its rerun noise (3.6%) is the highest of the three prompts, possibly because it generates longer reasoning text. It also produces about 40 times as many output tokens per call as rules.

**4. Neighbor is the hardest subset.** Under all three prompts Neighbor has the lowest accuracy (69–78%) and the highest flip rate after swapping. These distractors answer a closely related question; telling them apart requires understanding exactly what the instruction asks, which neither the rules nor brief reasoning fully achieve.

**5. GPTOut is an exception.** On this subset neither rules nor reasoning_first improves accuracy; both are slightly lower. Its share of longer gold outputs (45%) is close to Natural, so its distractors differ from the other adversarial subsets. With only 47 pairs and wide CIs, no conclusion should be drawn.

**Practical takeaway:** Telling the judge not to be position-biased does not remove position bias, and in this experiment it made it worse. To control position bias, judge both orders (average them, or count only consistent verdicts), or have the model reason before deciding.

## 6. Limitations

- Only one judge model, and each condition was run once (plus one identical rerun); the findings may not generalise to other models.
- GPTOut (47 pairs) and Manual (46 pairs) are small, so per-subset results are descriptive. The main conclusions rest on Adversarial (all) and the full sample.
- `reasoning_first` is our own prompt, not the paper's CoT prompt; its results should not be compared directly with the paper's CoT numbers.
- `reasoning_first` differs from `vanilla` in three ways at once: it asks for reasoning, changes the output format (a final "Verdict:" line), and raises max_tokens (2048 vs 20). The +6.1pp gain can only be attributed to the prompt as a whole, not to reasoning alone. By contrast, `rules` differs from `vanilla` only by the three rules, so that comparison is cleaner.
- The length analysis in 4.4 is a post-hoc descriptive split, without CIs or control for subset composition.
- The paper's other strategies (Metrics, Reference, Swap) were not reproduced.

## 7. Reproduce

Run from this folder:

```bash
python analyze.py                                            # rebuild all tables from the saved judgments
python run_judge.py --prompt rules                           # rules: both orders (838 calls)
python run_judge.py --prompt rules --repeats 2 --orders orig # rules: identical rerun (419 calls)
```

Commands for the other prompts are in [README.md](README.md).
