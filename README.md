# Beyond Agreement: Auditing LLM-as-a-Judge across Tasks

Reproduction package for the DSC 261 report. It reanalyzes saved judge outputs
from JudgeBench, LLMBar, MT-Bench, FC-RewardBench, and EPITOME. No model API key,
model download, or paid inference is required.

## Quick start

Use Python 3.12, the version used to validate this package. From the project root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py --list
python reproduce.py --benchmark all
```

On Windows, activate with `.venv\Scripts\activate` instead. Installing packages
requires network access; the analysis commands use bundled records and block
network connections. Dependencies, including transitive dependencies, are pinned
with hashes in `requirements.txt`.

Each benchmark writes to `reproduced/<benchmark>/`. The runner prints `PASS` only
after its checks pass and writes `reproduced/reproduction-all.json` plus a log for
each benchmark. It returns a nonzero exit code if any benchmark fails. The saved
reference results in `results/` are never overwritten.

Some recomputed statistics differ from the original manuscript or archived
tables. These runs are explicitly labeled `passed_with_differences`, with the
original value, recomputed value, and explanation in `reproduction.json`.
This status means the checks on the saved records passed; it does not claim
that every manuscript number matched. See [validation notes](docs/validation.md).

```sh
# Run one benchmark.
python reproduce.py --benchmark fc_rewardbench

# Check packaged files and dependencies without running analysis.
python reproduce.py --benchmark all --check

# Keep a second run separate from the first.
python reproduce.py --benchmark all --output reproduced/second-run
```

Selected output subdirectories must be new or empty. If you already ran all five
benchmarks, use a new `--output` path when rerunning one of them.

## Project layout

```text
benchmarks/
  judgebench/        JudgeBench code, inputs, and saved judgments
  llmbar/            LLMBar code, inputs, and saved judgments
  mtbench/           MT-Bench code, inputs, and saved judgments
  fc_rewardbench/    FC-RewardBench code, inputs, and raw request ledger
  epitome/           EPITOME code, inputs, and saved judgments
results/            Packaged reference tables, reports, and figures
docs/               Result-to-code map, provenance, and validation notes
reproduce.py        Unified offline entry point
checksums.sha256    Integrity checks for benchmark files and reference results
reproduced/         Generated results and logs; excluded from Git
```

The benchmark READMEs explain their input records, output files, and statistical
conventions. [Reproducibility details](docs/reproducibility.md) map paper findings
to the data and analysis that produce them. [Provenance](docs/provenance.md)
records the source revision, naming changes, and material left in Git history.

## What is reproduced

This package recomputes statistics from the recorded model outputs. It does not
query the hosted judge again. A fresh model run is a different experiment and
can produce different verdicts, even at temperature zero.

The runner verifies release-file checksums before executing the selected
analyses. Each benchmark then checks reported counts or metrics against its
reference records and writes a machine-readable `reproduction.json`. The
[validation notes](docs/validation.md) describe the completed checks and any
differences between recomputed statistics and manuscript rounding.

The study uses one judge family with task-specific prompts, labels, sampling,
and model versions. Cross-task comparisons are descriptive. The saved records
and the benchmark-specific limitations remain part of the interpretation.

## Source and attribution

Prepared from [WItaZhang/dsc261_final](https://github.com/WItaZhang/dsc261_final)
for the report *Beyond Agreement: Auditing LLM-as-a-Judge across Tasks*.
Report authors: Qianqian Zhang, Yinyi Liu, Shiyi Wang, Shu Wang, and Jiani Zhong.
Dataset sources are documented alongside each benchmark and its provenance;
consult the upstream sources for their license terms. This reorganization
does not relicense them.
