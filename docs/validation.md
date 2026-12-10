# Validation record

Validated on 2026-12-10 with CPython 3.12.15 on macOS arm64 and the exact
dependencies in `requirements.txt`. The unified entry point was run against
all five benchmarks with network access disabled in its Python subprocesses
and model API-key environment variables removed.

## Saved-output reproduction

| Benchmark | Checks passed | Status | Reference comparison |
|---|---:|---|---|
| JudgeBench | 25 | `passed_with_differences` | Four original CSV tables match byte for byte. Two newly implemented consistent-only intervals differ from the manuscript. |
| LLMBar | 21 | `passed` | Original report and flip-example CSV match byte for byte; all main/subset/length/T=0.7/token analyses are retained. |
| MT-Bench | 14 | `passed_with_differences` | Original per-pair table matches numerically, and key point estimates/counts agree. Three intervals differ from the manuscript. |
| FC-RewardBench | 32 | `passed` | Nine reference files match byte for byte, including paired-effect intervals. |
| EPITOME | 16 | `passed` | Four original CSVs match within rtol=1e-9 and atol=1e-12. Agreement, calibration, entropy AUROC, and warmth checks pass. |
| **Total** | **108** | **`passed_with_differences`** | **Five explicitly documented interval differences.** |

The point estimates associated with the following intervals agree. The interval
endpoints do not all reproduce the draft, so the package keeps both values.

| Statistic | Draft 95% interval | Deterministic recomputation |
|---|---|---|
| JudgeBench direct consistent-only accuracy (76.9%) | [73.2%, 80.7%] | [72.7%, 80.8%] |
| JudgeBench reasoning-first consistent-only accuracy (91.8%) | [89.3%, 94.0%] | [89.3%, 94.1%] |
| MT-Bench full-sample agreement (63.9%) | [59.6%, 68.2%] | [59.8%, 68.2%] |
| MT-Bench GPT-4 minus human preference gap (7.7 pp) | [4.9, 10.5] pp | [5.0, 10.3] pp |
| MT-Bench controlled GPT-4 minus DeepSeek gap (-0.5 pp) | [-4.2, 2.9] pp | [-4.0, 2.9] pp |

The JudgeBench conditional-accuracy calculation and MT-Bench full-sample
calculation were absent from the originally released analysis entry points.
They are now computed from saved item-level records using 2,000 question-cluster
bootstrap draws with seed 0. Their earlier manuscript interval calculations
still require author reconciliation. For the MT-Bench GPT-4 comparison, sorting
comparison keys before sampling removes the old dependence on Python set
iteration order. Seeds were not tuned to match the earlier intervals.

For MT-Bench full-sample agreement, the original concatenate-clusters bootstrap
and the equivalent optimized weighted implementation produced identical
replicate statistics. This rules out that optimization as the cause of the
interval difference.

## Runner and output protection

Eight runner tests cover modified/missing input detection, rejection of empty
or failed benchmark checks, disclosure of reference differences, actual socket
blocking, missing-guard detection, preflight detection of existing logs, and
preservation of existing outputs by the direct MT-Bench/EPITOME entry points.

Each benchmark writes generated files separately from submitted reference
results. FC's SQLite database is restored only in a temporary directory and
removed afterward. The original compressed ledger is unchanged. No judge
requests were made during packaging or validation.

## Submission archive check

A `git archive` ZIP of code commit `12c77e8` was extracted into a fresh temporary
directory, without `.git`, `.venv`, bytecode, or earlier reproduced outputs.
Using the same pinned external Python environment, all eight runner tests and
all 108 benchmark checks passed again with the same five disclosed interval
differences. The integrity check also passed after the run. This verifies that
the submission does not depend on the original checkout path or local dataset
caches. The subsequent documentation-only commit records this verification.
