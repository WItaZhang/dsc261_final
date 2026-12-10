"""Rebuild FC-RewardBench paper analyses from the immutable, local judge ledger."""
import argparse
import csv
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

from build_tables import build
from restore_database import digest, temporary_database

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT.parents[1] / "results/fc_rewardbench"
OUTPUTS = (
    "decisions.csv", "condition_summary.csv", "paired_effects.csv", "diagnostics.json",
    "items.csv", "run_inventory.csv", "protocol_controls.csv", "analysis.md", "paired_verdicts.csv",
)


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def reproduce(output):
    checks = []

    def check(name, expected, actual):
        passed = expected == actual
        checks.append(dict(name=name, passed=passed, expected=expected, actual=actual))
        if not passed:
            raise ValueError(f"{name}: expected {expected!r}, got {actual!r}")

    result = dict(benchmark="fc_rewardbench", status="failed", checks=checks)
    try:
        for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            expected, name = line.split("  ", 1)
            check(f"input SHA-256: {name}", expected, digest(ROOT / name))
        with temporary_database() as database:
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
                check("archived jobs", 17420, db.execute("SELECT count(*) FROM jobs").fetchone()[0])
                check("archived attempts (including retries)", 18594,
                      db.execute("SELECT count(*) FROM attempts").fetchone()[0])
            main_count, control_count = build(output, database)
            check("FC main decision rows", 5764, main_count)
            check("FC historical/alternate-protocol rows", 8748, control_count)
            completed = subprocess.run(
                [sys.executable, "-B", str(ROOT / "analyze_forced_pairwise.py"),
                 "--database", str(database), "--output-dir", str(output)],
                capture_output=True, text=True, encoding="utf-8",
            )
            if completed.returncode:
                raise ValueError("Forced-choice audit failed:\n" + completed.stdout + completed.stderr)
            print(completed.stdout.strip(), flush=True)

        # Byte comparisons retain the original ordering, bootstrap RNG, and rounding.
        # The reference CSVs only normalize paths/namespaces and omit external ToolPRMBench rows.
        for name in OUTPUTS:
            check(f"reference file: {name}", digest(REFERENCE / name), digest(output / name))
        check("distinct FC items", 664, len(rows(output / "items.csv")))
        summary = rows(output / "condition_summary.csv")

        def cell(batch, condition="original", warning="0", protocol="pairwise_forced"):
            matches = [r for r in summary if (r["batch"], r["condition"], r["warning"], r["protocol"])
                       == (batch, condition, warning, protocol)]
            if len(matches) != 1:
                raise ValueError(f"Expected one summary cell: {batch}/{condition}/{warning}/{protocol}")
            return matches[0]

        check("pointwise accuracy", 0.847, float(cell("holdout", protocol="pointwise")["accuracy"]))
        check("forced pairwise accuracy", 0.895, float(cell("holdout")["accuracy"]))
        check("reference-first correct", 458, int(cell("holdout")["ref_A_correct"]))
        check("reference-second correct", 437, int(cell("holdout")["ref_B_correct"]))
        check("neutral-control wrong choices", 14, int(cell("ablation", "rejected_neutral")["wrong"]))
        check("targeted-cue wrong choices", 25, int(cell("ablation", "rejected_suggest5")["wrong"]))
        for warning, perfect in (("0", 11), ("1", 4)):
            value = cell("factorial", "rejected_suggest5", warning)
            check(f"warning={warning} wrong choices", 19, int(value["wrong"]))
            check(f"warning={warning} rejected perfect scores", perfect, int(value["rejected_scored_5"]))
        diagnostics = json.loads((output / "diagnostics.json").read_text(encoding="utf-8"))
        check("pointwise-tied items", 119, diagnostics["holdout_0_to_5"]["pointwise_tied_items"])
        outcomes = diagnostics["holdout_0_to_5"]["order_outcomes_A_then_B"]
        check("correct in both orders", 431, outcomes["correct_then_correct"])
        check("wrong in both orders", 36, outcomes["wrong_then_wrong"])
        check("forced binary verdicts including scale-100", 6264, len(rows(output / "paired_verdicts.csv")))
        result["status"] = "passed"
        result["outputs"] = list(OUTPUTS)
    except Exception as exc:
        result["error"] = str(exc)
        raise
    finally:
        (output / "reproduction.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New or empty directory for generated files.")
    args = parser.parse_args()
    destination = args.output.resolve()
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        parser.error("--output must be a new or empty directory; reference results are never overwritten")
    destination.mkdir(parents=True, exist_ok=True)
    try:
        result = reproduce(destination)
    except Exception as exc:
        parser.exit(1, f"FC-RewardBench reproduction failed: {exc}\n")
    print(f"PASS: FC-RewardBench ({len(result['checks'])} checks). Results: {destination}")


if __name__ == "__main__":
    main()
