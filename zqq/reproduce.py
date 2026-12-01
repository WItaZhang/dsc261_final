"""Verify the release, replay every collection manifest and rebuild the analyses offline."""
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from build_tables import ROOT, STUDY, build

TABLES = (
    "team/fc_decisions.csv", "team/fc_condition_summary.csv", "team/fc_paired_effects.csv",
    "team/fc_checks.json", "catalog/other_decisions.csv", "catalog/runs.csv", "catalog/items.csv",
)

# These numeric artifacts and analysis reports were saved during the experiments.
RESULTS = (
    "study_results.json", "study_results_all.json", "replication_results.json",
    "briefing/holdout-500.csv", "briefing/scale-comparison.csv", "briefing/scale-comparison.json",
    "briefing/ablation-verdicts.csv", "briefing/ablation-results.json",
    "briefing/FC-164-verdicts.csv", "briefing/FC-164-results.json",
    "briefing/FC-forced-pairwise-verdicts.csv", "briefing/FC-forced-pairwise-report.md",
    "briefing/导师汇报.html", "briefing/百分制与消融.html", "briefing/FC-RewardBench主实验.html",
)

# Call only deterministic builders and report functions. All historical write paths
# resolve inside a temporary copy, including legacy modules that write when imported.
CHECK_JOBS = """
from contextlib import closing
import sqlite3
import ablation, forced_pairwise, judge_study, nighttime, scale100
with closing(sqlite3.connect("study.sqlite3")) as db:
    judge_study.initialize(db)
    planned = sorted(nighttime.tasks(db))
    saved = db.execute("SELECT id,phase,body FROM jobs WHERE phase='night' ORDER BY id").fetchall()
    if planned != saved:
        raise ValueError("Frozen night requests differ")
    scale100.prepare(db)
    ablation.prepare(db)
    ablation.prepare(db, group="repeat", phase="fc_ablation")
    forced_pairwise.prepare(db)
"""
OLDER_REPORTS = """
import sqlite3
from contextlib import closing
import ablation, nighttime
with closing(sqlite3.connect("file:study.sqlite3?mode=ro", uri=True)) as db:
    nighttime.report(db)
    ablation.report(db)
"""


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def verify_release():
    lines = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    for line in lines:
        expected, name = line.split("  ", 1)
        if digest(ROOT / name) != expected:
            raise ValueError(f"Release checksum differs for {name}")
    print(f"Verified {len(lines)} release checksums.", flush=True)


def run_in_snapshot(directory, *args):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("OPENROUTER_API_KEY", None)
    proc = subprocess.run([sys.executable, "-B", *args], cwd=directory, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    if proc.returncode:
        raise RuntimeError(f"Rebuild failed in {args[0]}:\n{proc.stdout[-4000:]}")


def restore_holdout_csv(briefing):
    with (briefing / "scale-comparison.csv").open(encoding="utf-8", newline="") as src:
        rows = [r for r in csv.DictReader(src) if r["scale"] == "5"]
    with (briefing / "holdout-500.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["test_id", "score_gold", "score_rejected", "pair_winner_gold_first", "pair_winner_gold_second"])
        writer.writerows([r["test_id"], r["good"], r["bad"], r["winner_good_first"], r["winner_bad_first"]]
                         for r in rows)


def rebuild_historical(work):
    work.mkdir()
    for script in STUDY.glob("*.py"):
        shutil.copyfile(script, work / script.name)
    shutil.copytree(STUDY / "data", work / "data")
    shutil.copyfile(STUDY / "study.sqlite3", work / "study.sqlite3")
    notes = Path("briefing/讲稿.md")
    (work / notes.parent).mkdir()
    shutil.copyfile(STUDY / notes, work / notes)

    run_in_snapshot(work, "-c", CHECK_JOBS)
    print("Rebuilt the requested messages for all eight raw job phases.", flush=True)
    run_in_snapshot(work, "analyze_study.py")
    run_in_snapshot(work, "analyze_study.py", "--all")
    run_in_snapshot(work, "-c", OLDER_REPORTS)
    run_in_snapshot(work, "analyze_scale100.py")
    restore_holdout_csv(work / "briefing")
    run_in_snapshot(work, "analyze_fc_ablation.py")
    run_in_snapshot(work, "-c", "import briefing_html; briefing_html.previous(); briefing_html.updated()")
    run_in_snapshot(work, "analyze_forced_pairwise.py")


def check_paths(generated_root, expected_root, names):
    for name in names:
        if digest(generated_root / name) != digest(expected_root / name):
            raise ValueError(f"Regenerated file differs from the release: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Save verified results in a new or empty directory.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Use standard Python without -O. The original audits use assertions.")
    dest = args.output.resolve() if args.output else None
    if dest and dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        parser.error("--output must be a new or empty directory")
    verify_release()
    with TemporaryDirectory(prefix="zqq_replay_") as temp:
        stage = Path(temp)
        tables = stage / "tables"
        team_count, other_count = build(tables)
        check_paths(tables, ROOT, TABLES)
        print(f"Reproduced {team_count:,} report decisions and {other_count:,} supplementary/historical decisions.", flush=True)
        work = stage / "study"
        rebuild_historical(work)
        check_paths(work, STUDY, RESULTS)
        print(f"Reproduced all {len(RESULTS)} archived analysis outputs.", flush=True)
        if dest:
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copytree(tables, dest, dirs_exist_ok=True)
            for name in RESULTS:
                target = dest / "study" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(work / name, target)
            print(f"Saved verified tables and reports to {dest}")
    print("PASS. Reproduction completed offline.")


if __name__ == "__main__":
    main()
