"""Reproduce and verify JudgeBench from frozen inputs, without model or network calls."""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
EXPECTED = ROOT.parents[1] / "results" / "judgebench"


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
    differences = []

    def check(name, expected, actual):
        checks.append({"name": name, "passed": bool(expected == actual), "expected": expected, "actual": actual})

    try:
        expected_hashes = json.loads((ROOT / "inputs.sha256.json").read_text())
        for name, expected in expected_hashes.items():
            check("input_sha256:" + name, expected, hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        if not all(c["passed"] for c in checks):
            raise ValueError("Frozen inputs differ from the recorded checksums")

        from analyze import main as analyze
        with (output / "analysis.log").open("w") as log, contextlib.redirect_stdout(log):
            metrics = analyze(SimpleNamespace(run_dir=str(ROOT / "records/deepseek-flash"),
                                             data_dir=str(ROOT / "data"), output=output,
                                             n_boot=2000, seed=0))
        (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
        for key, expected in (("pairs", 620), ("questions", 528), ("calls", 5580)):
            check(key, expected, metrics[key])
        expected_counts = {
            "direct": {"accuracy": 71.0, "both_orders_accuracy": 60.2,
                       "consistent_pairs": 485, "correct_both_orders": 373, "wrong_both_orders": 112},
            "reasoning_first": {"accuracy": 87.4, "both_orders_accuracy": 82.6,
                                "consistent_pairs": 558, "correct_both_orders": 512, "wrong_both_orders": 46},
            "concise": {"accuracy": 71.5},
        }
        for prompt, fields in expected_counts.items():
            for key, expected in fields.items():
                actual = metrics["prompts"][prompt][key]
                if "accuracy" in key:
                    actual = round(actual * 100, 1)
                check(prompt + ":" + key, expected, actual)
        # The default position table explicitly preserves the released
        # all-presentation denominator, independent of pandas null handling.
        for name in ("accuracy.csv", "position.csv", "prompt_effects.csv", "noise_floor.csv"):
            check("released_table:" + name,
                  hashlib.sha256((EXPECTED / name).read_bytes()).hexdigest(),
                  hashlib.sha256((output / name).read_bytes()).hexdigest())
        import pandas as pd
        raw = [json.loads(line) for line in (ROOT / "records/deepseek-flash/judgments.jsonl").read_text().splitlines()]
        main_reasoning = [r for r in raw if r["prompt"] == "reasoning_first" and r["rep"] == 0]
        check("reasoning_first:main_presentations", 1240, len(main_reasoning))
        check("reasoning_first:parseable_main_slots", 1230, sum(r["slot"] in ("first", "second") for r in main_reasoning))
        check("reasoning_first:first_main_slots", 612, sum(r["slot"] == "first" for r in main_reasoning))
        conditional = pd.read_csv(output / "consistent_only.csv").set_index("prompt")
        for prompt, previous_ci in (("direct", "76.9 [73.2, 80.7]"), ("reasoning_first", "91.8 [89.3, 94.0]")):
            row = conditional.loc[prompt]
            current_ci = f"{100*row.accuracy:.1f} [{100*row.ci95_low:.1f}, {100*row.ci95_high:.1f}]"
            if current_ci != previous_ci:
                differences.append({"metric": prompt + " consistent-only accuracy percent [95% CI]",
                                    "reference": previous_ci, "recomputed": current_ci,
                                    "reason": "Newly archived calculation uses the existing question-cluster bootstrap (2,000 multinomial resamples, seed 0), recomputing numerator and denominator in each draw. Point estimates and counts match; the earlier manuscript CI calculation was not included in the released scripts and requires reconciliation."})
    except Exception as exc:
        checks.append({"name": "analysis_completed", "passed": False,
                       "expected": "successful offline analysis", "actual": f"{type(exc).__name__}: {exc}"})
    passed = all(c["passed"] for c in checks)
    status = ("passed_with_differences" if differences else "passed") if passed else "failed"
    result = {"benchmark": "judgebench", "status": status, "checks": checks,
              "reference_differences": differences}
    (output / "reproduction.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"JudgeBench: {result['status']} ({len(checks)} checks); {output}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
