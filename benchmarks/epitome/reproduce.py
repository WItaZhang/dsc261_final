#!/usr/bin/env python3
"""Recompute EPITOME results from bundled records, without model or network calls."""
import argparse
import contextlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

import pandas as pd
from pandas.testing import assert_frame_equal
import epitome_analyze as analysis

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT.parents[1] / "results" / "epitome"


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

    def check(name, expected, actual):
        checks.append({"name": name, "passed": expected == actual, "expected": expected, "actual": actual})

    try:
        with (out / "analysis.log").open("w") as log, contextlib.redirect_stdout(log):
            analysis.main(out)
        for filename in ("consistency.csv", "self_consistency.csv", "robustness.csv", "sensitivity.csv"):
            expected = pd.read_csv(ARCHIVE / filename)
            actual = pd.read_csv(out / filename)
            try:
                assert_frame_equal(actual, expected, check_dtype=False, check_exact=False, rtol=1e-9, atol=1e-12)
                detail = "all rows and columns match within rtol=1e-9, atol=1e-12"
                passed = True
            except AssertionError as exc:
                detail = str(exc)
                passed = False
            checks.append({"name": "archived_" + filename, "passed": passed,
                           "expected": "all rows and columns match within rtol=1e-9, atol=1e-12", "actual": detail})
        pairs = pd.read_csv(ROOT / "data" / "pairs.csv")
        check("source_pairs", 3023, len(pairs))
        check("intervention_subset", 500, int(pairs.in_subset.sum()))
        consistency = pd.read_csv(out / "consistency.csv")
        base = consistency[consistency.condition == "base (all pairs)"].set_index("dim")
        for dim, expected in {"ER": 0.438, "IP": 0.325, "EX": 0.596}.items():
            check("baseline_kappa_" + dim, expected, round(float(base.loc[dim, "kappa"]), 3))
        cal = pd.read_csv(out / "calibration.csv").set_index("dim")
        for metric, expected in {"acc": 0.521, "mean_conf": 0.845, "ECE": 0.324}.items():
            check("IP_calibration_" + metric, expected, round(float(cal.loc["IP", metric]), 3))
        uncertainty = pd.read_csv(out / "uncertainty.csv").set_index("dim")
        for dim, expected in {"ER": 0.833, "IP": 0.873, "EX": 0.941}.items():
            check("entropy_instability_AUROC_" + dim, expected,
                  round(float(uncertainty.loc[dim, "AUROC(entropy→unstable across conditions)"]), 3))
        warm = analysis.load("sens_add_warmth")
        check("warmth_ER_maximum", 500, int((warm.ER == 2).sum()))
    except Exception as exc:
        checks.append({"name": "analysis_completed", "passed": False,
                       "expected": "successful analysis", "actual": f"{type(exc).__name__}: {exc}"})
    passed = bool(checks) and all(item["passed"] for item in checks)
    result = {"benchmark": "epitome", "status": "passed" if passed else "failed", "checks": checks}
    (out / "reproduction.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"EPITOME: {result['status']} ({sum(c['passed'] for c in checks)}/{len(checks)} checks); {out}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
