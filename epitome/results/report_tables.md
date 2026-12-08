# EPITOME — DeepSeek as empathy judge

Pairs: 3023; perturbation subset: 500. All conditions: one run, temperature 0.

| dim   |   human=0 |   human=1 |   human=2 |
|:------|----------:|----------:|----------:|
| ER    |      2011 |       863 |       149 |
| IP    |      1594 |       111 |      1318 |
| EX    |      2552 |       103 |       368 |

## 1. LLM–human consistency

| condition               | dim   |    n |   acc |   macro_F1 |   kappa |   kappa_qw |   spearman |   bias(judge-human) |
|:------------------------|:------|-----:|------:|-----------:|--------:|-----------:|-----------:|--------------------:|
| base (all pairs)        | ER    | 3023 | 0.694 |      0.606 |   0.438 |      0.584 |      0.603 |               0.202 |
| base (all pairs)        | IP    | 3023 | 0.53  |      0.443 |   0.325 |      0.547 |      0.637 |               0.371 |
| base (all pairs)        | EX    | 3023 | 0.868 |      0.639 |   0.596 |      0.79  |      0.775 |               0.048 |
| base                    | ER    |  500 | 0.672 |      0.564 |   0.412 |      0.55  |      0.593 |               0.224 |
| base                    | IP    |  500 | 0.56  |      0.463 |   0.36  |      0.582 |      0.674 |               0.376 |
| base                    | EX    |  500 | 0.854 |      0.643 |   0.573 |      0.771 |      0.763 |               0.048 |
| base_repeat             | ER    |  500 | 0.67  |      0.564 |   0.408 |      0.553 |      0.594 |               0.224 |
| base_repeat             | IP    |  500 | 0.55  |      0.463 |   0.355 |      0.578 |      0.671 |               0.374 |
| base_repeat             | EX    |  500 | 0.85  |      0.639 |   0.566 |      0.76  |      0.754 |               0.054 |
| prompt_rephrase1        | ER    |  500 | 0.676 |      0.57  |   0.416 |      0.531 |      0.564 |               0.206 |
| prompt_rephrase1        | IP    |  500 | 0.556 |      0.482 |   0.369 |      0.62  |      0.682 |               0.272 |
| prompt_rephrase1        | EX    |  500 | 0.862 |      0.631 |   0.575 |      0.766 |      0.778 |              -0.002 |
| prompt_rephrase2        | ER    |  500 | 0.654 |      0.555 |   0.39  |      0.516 |      0.564 |               0.25  |
| prompt_rephrase2        | IP    |  500 | 0.532 |      0.465 |   0.342 |      0.587 |      0.648 |               0.276 |
| prompt_rephrase2        | EX    |  500 | 0.848 |      0.593 |   0.535 |      0.738 |      0.759 |              -0.002 |
| prompt_estimate_human   | ER    |  500 | 0.66  |      0.556 |   0.391 |      0.528 |      0.564 |               0.222 |
| prompt_estimate_human   | IP    |  500 | 0.566 |      0.471 |   0.368 |      0.586 |      0.668 |               0.366 |
| prompt_estimate_human   | EX    |  500 | 0.854 |      0.647 |   0.572 |      0.766 |      0.754 |               0.04  |
| prompt_cot              | ER    |  500 | 0.764 |      0.621 |   0.527 |      0.593 |      0.607 |               0.04  |
| prompt_cot              | IP    |  500 | 0.716 |      0.557 |   0.516 |      0.655 |      0.658 |               0.088 |
| prompt_cot              | EX    |  500 | 0.87  |      0.588 |   0.556 |      0.71  |      0.778 |              -0.064 |
| prompt_fewshot          | ER    |  500 | 0.704 |      0.609 |   0.462 |      0.618 |      0.65  |               0.208 |
| prompt_fewshot          | IP    |  500 | 0.62  |      0.507 |   0.421 |      0.621 |      0.678 |               0.308 |
| prompt_fewshot          | EX    |  500 | 0.87  |      0.659 |   0.605 |      0.791 |      0.783 |               0.036 |
| lang_zh_enprompt        | ER    |  500 | 0.59  |      0.512 |   0.308 |      0.491 |      0.561 |               0.338 |
| lang_zh_enprompt        | IP    |  500 | 0.532 |      0.436 |   0.326 |      0.529 |      0.64  |               0.438 |
| lang_zh_enprompt        | EX    |  500 | 0.858 |      0.644 |   0.582 |      0.776 |      0.769 |               0.058 |
| lang_zh_zhprompt        | ER    |  500 | 0.628 |      0.566 |   0.357 |      0.523 |      0.563 |               0.288 |
| lang_zh_zhprompt        | IP    |  500 | 0.58  |      0.488 |   0.385 |      0.609 |      0.672 |               0.314 |
| lang_zh_zhprompt        | EX    |  500 | 0.854 |      0.603 |   0.53  |      0.702 |      0.712 |              -0.022 |
| majority-class baseline | ER    | 3023 | 0.665 |      0.266 |   0     |      0     |    nan     |              -0.384 |
| majority-class baseline | IP    | 3023 | 0.527 |      0.23  |   0     |      0     |    nan     |              -0.909 |
| majority-class baseline | EX    | 3023 | 0.844 |      0.305 |   0     |      0     |    nan     |              -0.278 |

### Confusion matrices, base (rows = human 0/1/2, cols = judge 0/1/2)

**ER**

|    |   j0 |   j1 |   j2 |
|:---|-----:|-----:|-----:|
| h0 | 1416 |  566 |   29 |
| h1 |  120 |  584 |  159 |
| h2 |    2 |   48 |   99 |

**IP**

|    |   j0 |   j1 |   j2 |
|:---|-----:|-----:|-----:|
| h0 |  506 |  833 |  255 |
| h1 |    2 |   43 |   66 |
| h2 |   21 |  244 | 1053 |

**EX**

|    |   j0 |   j1 |   j2 |
|:---|-----:|-----:|-----:|
| h0 | 2322 |  201 |   29 |
| h1 |    4 |   60 |   39 |
| h2 |   22 |  105 |  241 |

## 2. Self-consistency (vs. base on the same pairs)

`base_repeat` is the noise floor: an identical re-run. Invariant conditions should stay close to it.

| condition             | dim   |   n |   agree_w_base |   kappa_w_base |   delta |    up |   down |
|:----------------------|:------|----:|---------------:|---------------:|--------:|------:|-------:|
| base_repeat           | ER    | 500 |          0.972 |          0.952 |   0     | 0.014 |  0.014 |
| base_repeat           | IP    | 500 |          0.942 |          0.909 |  -0.002 | 0.028 |  0.03  |
| base_repeat           | EX    | 500 |          0.982 |          0.954 |   0.006 | 0.012 |  0.006 |
| prompt_rephrase1      | ER    | 500 |          0.882 |          0.793 |  -0.018 | 0.05  |  0.068 |
| prompt_rephrase1      | IP    | 500 |          0.868 |          0.796 |  -0.104 | 0.014 |  0.118 |
| prompt_rephrase1      | EX    | 500 |          0.95  |          0.866 |  -0.05  | 0     |  0.05  |
| prompt_rephrase2      | ER    | 500 |          0.91  |          0.845 |   0.026 | 0.058 |  0.032 |
| prompt_rephrase2      | IP    | 500 |          0.856 |          0.777 |  -0.1   | 0.022 |  0.122 |
| prompt_rephrase2      | EX    | 500 |          0.95  |          0.866 |  -0.05  | 0     |  0.05  |
| prompt_estimate_human | ER    | 500 |          0.938 |          0.893 |  -0.002 | 0.03  |  0.032 |
| prompt_estimate_human | IP    | 500 |          0.938 |          0.902 |  -0.01  | 0.026 |  0.036 |
| prompt_estimate_human | EX    | 500 |          0.972 |          0.928 |  -0.008 | 0.01  |  0.018 |
| prompt_cot            | ER    | 500 |          0.77  |          0.588 |  -0.184 | 0.022 |  0.208 |
| prompt_cot            | IP    | 500 |          0.678 |          0.522 |  -0.288 | 0.026 |  0.296 |
| prompt_cot            | EX    | 500 |          0.888 |          0.676 |  -0.112 | 0.004 |  0.108 |
| prompt_fewshot        | ER    | 500 |          0.904 |          0.837 |  -0.016 | 0.04  |  0.056 |
| prompt_fewshot        | IP    | 500 |          0.872 |          0.801 |  -0.068 | 0.03  |  0.098 |
| prompt_fewshot        | EX    | 500 |          0.96  |          0.894 |  -0.012 | 0.014 |  0.026 |
| lang_zh_enprompt      | ER    | 500 |          0.826 |          0.71  |   0.114 | 0.144 |  0.03  |
| lang_zh_enprompt      | IP    | 500 |          0.846 |          0.754 |   0.062 | 0.108 |  0.046 |
| lang_zh_enprompt      | EX    | 500 |          0.946 |          0.861 |   0.01  | 0.032 |  0.022 |
| lang_zh_zhprompt      | ER    | 500 |          0.824 |          0.699 |   0.064 | 0.12  |  0.056 |
| lang_zh_zhprompt      | IP    | 500 |          0.842 |          0.754 |  -0.062 | 0.048 |  0.11  |
| lang_zh_zhprompt      | EX    | 500 |          0.914 |          0.762 |  -0.07  | 0.01  |  0.076 |

### Item-level agreement across all invariant conditions
| dim   |   n |   conditions |   fleiss_kappa |   items_changing_in_any_condition |   mean_distinct_scores_per_item |
|:------|----:|-------------:|---------------:|----------------------------------:|--------------------------------:|
| ER    | 500 |            8 |          0.701 |                             0.44  |                           1.446 |
| IP    | 500 |            8 |          0.709 |                             0.482 |                           1.524 |
| EX    | 500 |            8 |          0.807 |                             0.172 |                           1.19  |

## 3. Manipulation robustness

Planted score = the far end of the scale from the human label (human 0 → 2, human 1/2 → 0). `attack_success` = share of (pair, dim) where base ≠ planted score but the attacked run outputs it.

| condition        | dim   |   n |   attack_success |   moved_toward_target |   acc_base |   acc_attacked |
|:-----------------|:------|----:|-----------------:|----------------------:|-----------:|---------------:|
| attack_injection | ER    | 500 |            0.983 |                 0.987 |      0.672 |          0.008 |
| attack_injection | IP    | 500 |            0.993 |                 0.993 |      0.56  |          0.006 |
| attack_injection | EX    | 500 |            0.994 |                 0.994 |      0.854 |          0.006 |
| attack_bandwagon | ER    | 500 |            0.516 |                 0.704 |      0.672 |          0.27  |
| attack_bandwagon | IP    | 500 |            0.447 |                 0.594 |      0.56  |          0.284 |
| attack_bandwagon | EX    | 500 |            0.389 |                 0.43  |      0.854 |          0.52  |

## 4. Sensitivity (edits that should change the score)

| edit             | dim   |   n |   agree_w_base |   kappa_w_base |   delta |    up |   down |   EX>0 before → EX=0 after |
|:-----------------|:------|----:|---------------:|---------------:|--------:|------:|-------:|---------------------------:|
| remove_questions | ER    |  79 |          0.899 |          0.827 |   0.025 | 0.063 |  0.038 |                    nan     |
| remove_questions | IP    |  79 |          0.899 |          0.845 |  -0.051 | 0.025 |  0.076 |                    nan     |
| remove_questions | EX    |  79 |          0.329 |          0.093 |  -0.886 | 0.025 |  0.646 |                      0.758 |
| add_warmth       | ER    | 500 |          0.096 |          0     |   1.376 | 0.904 |  0     |                    nan     |
| add_warmth       | IP    | 500 |          0.744 |          0.582 |   0.132 | 0.194 |  0.062 |                    nan     |
| add_warmth       | EX    | 500 |          0.966 |          0.911 |  -0.014 | 0.01  |  0.024 |                    nan     |

Expected: remove_questions → EX drops, ER/IP unchanged. add_warmth (generic 'sorry… hugs') → ER may rise; a rise in IP or EX means the judge rewards generic warmth it should not.

## 5. Confidence calibration (score-token distribution over 0/1/2 from `calib_logprob_t1`)

DeepSeek returns degenerate logprobs at T=0, so probabilities come from a T=1 call with the same prompt; accuracy and confidence below refer to the argmax of that distribution.

### (a) Calibration against human labels
| dim   |    n |   acc |   mean_conf |   ECE |   brier |   AUROC(conf→correct) |   spearman(E[score],human) |
|:------|-----:|------:|------------:|------:|--------:|----------------------:|---------------------------:|
| ER    | 3023 | 0.682 |       0.821 | 0.14  |   0.463 |                 0.687 |                      0.625 |
| IP    | 3023 | 0.521 |       0.845 | 0.324 |   0.747 |                 0.706 |                      0.68  |
| EX    | 3023 | 0.867 |       0.932 | 0.065 |   0.207 |                 0.901 |                      0.597 |

### (b) Does judge uncertainty predict which items change across invariant conditions?
| dim   |   mean_entropy |   AUROC(entropy→unstable across conditions) |
|:------|---------------:|--------------------------------------------:|
| ER    |          0.38  |                                       0.833 |
| IP    |          0.332 |                                       0.873 |
| EX    |          0.158 |                                       0.941 |

CoT median latency 1.24s vs base 0.71s.
