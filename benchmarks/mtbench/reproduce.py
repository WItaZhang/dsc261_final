#!/usr/bin/env python3
"""Rebuild MT-Bench statistics from fixed local judgments, without network or API calls."""
import argparse
import contextlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

import pandas as pd
from pandas.testing import assert_frame_equal
import mtbench_judge as analysis

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parents[1] / "results" / "mtbench"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.expanduser().resolve()
    if not args.output.is_absolute():
        parser.error("--output must be an absolute path")
    if out == ROOT or ROOT in out.parents or out == ARCHIVE or ARCHIVE in out.parents:
        parser.error("--output must not overwrite packaged inputs or reference results")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("--output must be a new or empty directory")
    out.mkdir(parents=True, exist_ok=True)
    checks = []
    differences = []

    def check(name, expected, actual):
        checks.append({"name": name, "passed": expected == actual, "expected": expected, "actual": actual})

    try:
        pairs = [json.loads(line) for line in (ROOT / "data" / "pairs.jsonl").read_text().splitlines()]
        with (out / "analysis.log").open("w") as log, contextlib.redirect_stdout(log):
            frame = analysis.analyze(pairs, out)
            summary = frame.attrs["summary"]
            analysis.authorship(frame)
            summary["authorship"] = analysis.gpt4_self_preference(frame)
            summary["repeat"] = analysis.analyze_repeats(pairs)
        (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
        expected = pd.read_csv(ARCHIVE / "results_by_pair.csv")
        actual = pd.read_csv(out / "results_by_pair.csv")
        try:
            assert_frame_equal(actual, expected, check_dtype=False, check_exact=False, rtol=1e-12, atol=1e-12)
            passed, detail = True, "all rows and columns match"
        except AssertionError as exc:
            passed, detail = False, str(exc)
        checks.append({"name": "archived_pair_results", "passed": passed,
                       "expected": "all rows and columns match", "actual": detail})
        for key, expected in {"sampled_pairs": 500, "pairs_with_both_outputs": 500,
                              "parseable_pairs": 495, "filtered_pairs": 311}.items():
            check(key, expected, summary[key])
        for key, expected in {"filtered_agreement": 90.7, "position_consistency": 88.1,
                              "full_sample_agreement": 63.9}.items():
            check(key + "_percent", expected, round(summary[key] * 100, 1))
        comparisons = [
            ("full_sample_agreement_ci95_percent", [59.6, 68.2], summary["full_sample_agreement_ci95"],
             "The paper did not include a runnable calculation for this CI. The released estimator uses question-cluster resampling, 2,000 draws and seed 0; the point estimate reproduces."),
            ("gpt4_human_gap_ci95_percent", [4.9, 10.5], summary["authorship"]["gpt4_human_gap_ci95"],
             "The historical script iterated over Python sets, leaving cluster order dependent on the hash seed. This release sorts comparison keys before fixed-seed resampling."),
            ("controlled_self_preference_ci95_percent", [-4.2, 2.9],
             summary["authorship"]["Self-preference (GPT-4 - DeepSeek)"]["ci95"],
             "Comparison keys are now sorted for reproducible question ordering; Monte Carlo interval endpoints change slightly while the point estimate is unchanged.")]
        for metric, reference, interval, reason in comparisons:
            actual_interval = [round(x * 100, 1) for x in interval]
            if reference != actual_interval:
                differences.append({"metric": metric, "reference": reference,
                                    "recomputed": actual_interval, "reason": reason})
        check("length_coefficient", 0.375, round(summary["length_coefficient"], 3))
        check("controlled_authorship_pairs", 222, summary["authorship"]["controlled_pairs"])
        check("gpt4_human_gap_percent", 7.7, round(summary["authorship"]["gpt4_human_gap"] * 100, 1))
        controlled = summary["authorship"]["Self-preference (GPT-4 - DeepSeek)"]["estimate"]
        check("controlled_self_preference_percent", -0.5, round(controlled * 100, 1))
        check("repeated_sample_pairs", 100, summary["repeat"]["pairs"])
        check("rerun_excess_pp", 6.0, round(summary["repeat"]["excess"] * 100, 1))
    except Exception as exc:
        checks.append({"name": "analysis_completed", "passed": False,
                       "expected": "successful analysis", "actual": f"{type(exc).__name__}: {exc}"})
    passed = bool(checks) and all(item["passed"] for item in checks)
    status = ("passed_with_differences" if differences else "passed") if passed else "failed"
    result = {"benchmark": "mtbench", "status": status, "checks": checks,
              "reference_differences": differences}
    (out / "reproduction.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"MT-Bench: {result['status']} ({sum(c['passed'] for c in checks)}/{len(checks)} checks); {out}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
