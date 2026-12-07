# LLMBar: LLM-as-a-Judge for Instruction Following

Can an LLM judge pick the output that better follows an instruction, and does its verdict change when the two outputs are swapped?
Judge: DeepSeek-V4.1-Flash (non-thinking), T=0; all runs on 2026-12-07. Data: [LLMBar](https://github.com/princeton-nlp/LLMBar) (Zeng et al., ICLR 2024), 419 pairs.

Full write-up: [report.md](report.md) · All result tables: [results.md](results.md)

## Files

| File | Content |
|---|---|
| `run_judge.py` | Calls the judge; appends one JSON line per judgment to `judgments.jsonl` |
| `analyze.py` | Computes every reported number from the judgments; writes `results.md` |
| `judgments.jsonl` | Raw judgments, 3 prompts × 419 pairs × (2 orders + 1 identical rerun) = 3,771 rows |
| `judgments_t07.jsonl` | Supplementary run at T=0.7: 3 prompts × 100 pairs × 2 orders × 3 samples = 1,800 rows |
| `config.json` | Exact prompts, max_tokens and the settings/date of every run |
| `results.md` | All result tables with 95% cluster-bootstrap CIs |
| `report.md` | Experiment report |
| `flip_examples_neighbor.csv` | Neighbor items whose verdict flips after swapping (vanilla), for error analysis |

## Prompts

- `vanilla`: LLMBar repo's `Vanilla_NoRules.txt`, verbatim
- `rules`: LLMBar repo's `Vanilla.txt`, verbatim (vanilla + the paper's three evaluation rules)
- `reasoning_first`: same template as the JudgeBench sub-project's `reasoning_first`, adapted to instruction following (analyse each output, then give the verdict)

## Reproduce

```bash
pip install openai numpy pandas
python analyze.py          # rebuild results.md from the saved judgments (no API key needed)
```

To re-run the judge, put `DEEPSEEK_API_KEY=sk-...` in a `.env` file here (do not commit it). The dataset is downloaded to `data/` on the first run.

```bash
python run_judge.py --limit 10                                        # smoke test
python run_judge.py --prompt vanilla                                  # both orders (838 calls)
python run_judge.py --prompt vanilla --repeats 2 --orders orig        # identical rerun (419 calls)
# same two commands with --prompt rules and --prompt reasoning_first
python run_judge.py --prompt vanilla --repeats 3 --temperature 0.7 --per-split 20 --out judgments_t07.jsonl   # T=0.7 (600 calls)
# same T=0.7 command with --prompt rules and --prompt reasoning_first
```

Runs append and skip judgments already present, so an interrupted run resumes when the same command is repeated.

## Judgment fields

| Field | Meaning |
|---|---|
| `prompt` | `vanilla`, `reasoning_first` or `rules` (missing in the earliest rows = vanilla) |
| `id`, `split` | `<split>#<index>`; Natural or one of the four Adversarial subsets |
| `order` | `orig`: output_1 shown as (a); `swap`: output_2 shown as (a) |
| `repeat` | 0 = main run, 1 = identical rerun; 0–2 in the T=0.7 file |
| `raw` | the model's raw answer |
| `slot` | position picked: 1 = (a), 2 = (b); empty if unparseable |
| `choice`, `label`, `correct` | picked output in dataset numbering, gold label, whether they match |
