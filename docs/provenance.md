# Package provenance

The source is [WItaZhang/dsc261_final](https://github.com/WItaZhang/dsc261_final)
at commit `5016f2bf98d23868cf946f5b2fae7a72c9a51a84`. The reorganization branch is
`reproducibility/benchmark-package`.

| Source directory | Submission directory | Benchmark |
|---|---|---|
| `judgebench` | `benchmarks/judgebench` | JudgeBench |
| `lyy` | `benchmarks/llmbar` | LLMBar |
| `mtbench` | `benchmarks/mtbench` | MT-Bench |
| `zqq` | `benchmarks/fc_rewardbench` | FC-RewardBench |
| `epitome` | `benchmarks/epitome` | EPITOME |

The original model outputs are retained as analysis inputs. Precomputed final
tables and reports live under `results/<benchmark>`; new runs write separately
under `reproduced/`. Duplicate exports, temporary logs, bytecode, presentation
notes, and unrelated exploratory material are omitted from the submission
working tree. Their source versions remain available at the commit above.

Input snapshots needed by the original LLMBar and MT-Bench analyses have been
bundled so the unified entry point can run without network access. Their source
revisions, selection rules, and file hashes are documented alongside the data.

The repository-level `checksums.sha256` records the packaged benchmark code,
inputs, records, and reference outputs. These checksums detect local changes;
they are not a substitute for the source commit and dataset provenance.

## Statistical additions

The package adds explicit computation of JudgeBench consistent-only accuracy
and MT-Bench full-sample agreement, including their bootstrap intervals. These
are calculated from saved item-level records, not copied from manuscript text.
See [the result-to-code map](reproducibility.md) and
[the validation record](validation.md) for the estimands and comparison results.

The offline runner uses the pinned environment in `requirements.txt` and disables
network connections in its Python subprocesses. No new model judgments were
collected during packaging.
