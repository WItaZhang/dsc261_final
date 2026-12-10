"""Reproduce and verify LLMBar using frozen local data and saved judgments only."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
EXPECTED = ROOT.parents[1] / "results" / "llmbar"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New or empty absolute output directory.")
    args = parser.parse_args()
    output = args.output.resolve()
    if not args.output.is_absolute():
        parser.error("--output must be an absolute path")
    if output == ROOT or ROOT in output.parents or output == EXPECTED or EXPECTED in output.parents:
        parser.error("--output must not be inside the benchmark or archived results")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("--output must be new or empty")
    output.mkdir(parents=True, exist_ok=True)
    checks = []

    def check(name, expected, actual):
        checks.append({"name": name, "passed": bool(expected == actual), "expected": expected, "actual": actual})

    try:
        expected_hashes = json.loads((ROOT / "inputs.sha256.json").read_text())
        for name, expected in expected_hashes.items():
            check("input_sha256:" + name, expected, hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        if not all(c["passed"] for c in checks):
            raise ValueError("Frozen inputs differ from the recorded checksums")
        from analyze import load_dataset, main as analyze
        items = load_dataset(ROOT / "data")
        for name in ("judgments.jsonl", "judgments_t07.jsonl"):
            rows = [json.loads(line) for line in (ROOT / "records" / name).read_text().splitlines()]
            mismatches = [r["id"] for r in rows if r["id"] not in items or r["label"] != items[r["id"]]["label"]]
            check("dataset_ids_and_labels:" + name, [], mismatches)
        with (output / "analysis.log").open("w") as log, contextlib.redirect_stdout(log):
            metrics = analyze(ROOT / "records", output, ROOT / "data")
        (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
        for key, expected in (("pairs", 419), ("instructions", 418), ("calls", 3771), ("supplementary_calls", 1800)):
            check(key, expected, metrics[key])
        for prompt, expected_accuracy, expected_both in (("vanilla", 81.3, 75.2), ("reasoning_first", 87.5, 84.0)):
            check(prompt + ":accuracy", expected_accuracy, round(metrics["prompts"][prompt]["accuracy"] * 100, 1))
            check(prompt + ":both_orders_accuracy", expected_both,
                  round(metrics["prompts"][prompt]["both_orders_accuracy"] * 100, 1))
        # The released report includes subgroup, protocol, order, T=.7, length,
        # and token statistics; equality checks all of its original tables.
        for name in ("results.md", "flip_examples_neighbor.csv"):
            check("released_output:" + name,
                  hashlib.sha256((EXPECTED / name).read_bytes()).hexdigest(),
                  hashlib.sha256((output / name).read_bytes()).hexdigest())
    except Exception as exc:
        checks.append({"name": "analysis_completed", "passed": False,
                       "expected": "successful offline analysis", "actual": f"{type(exc).__name__}: {exc}"})
    passed = all(c["passed"] for c in checks)
    result = {"benchmark": "llmbar", "status": "passed" if passed else "failed", "checks": checks}
    (output / "reproduction.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"LLMBar: {result['status']} ({len(checks)} checks); {output}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
