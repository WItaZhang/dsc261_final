#!/usr/bin/env python3
"""Reanalyze the saved judge outputs through one offline entry point."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
COMMON_FILES = ("reproduce.py", "requirements.txt", "requirements.in", "tools/offline_guard/sitecustomize.py")
BENCHMARKS = {
    "judgebench": ("JudgeBench", ("numpy", "pandas")),
    "llmbar": ("LLMBar", ("numpy", "pandas")),
    "mtbench": ("MT-Bench", ("numpy", "pandas", "scipy", "statsmodels")),
    "fc_rewardbench": ("FC-RewardBench", ()),
    "epitome": ("EPITOME", ("numpy", "pandas", "scipy", "scikit-learn", "tabulate")),
}


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def verify_files(selected: list[str]) -> int:
    manifest = ROOT / "checksums.sha256"
    if not manifest.is_file():
        raise RuntimeError("Missing checksums.sha256; use a complete project checkout or submission archive.")
    prefixes = tuple(f"{base}/{name}/" for name in selected for base in ("benchmarks", "results"))
    checked = 0
    covered = set()
    shared = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        expected, name = line.split("  ", 1)
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"Unsafe path in checksum manifest: {name}")
        if not name.startswith(prefixes) and name not in COMMON_FILES:
            continue
        path = ROOT / relative
        if not path.is_file() or digest(path) != expected:
            raise RuntimeError(f"Missing or changed release file: {name}")
        if name in COMMON_FILES:
            shared.add(name)
        else:
            covered.add(relative.parts[1])
        checked += 1
    missing = set(selected) - covered
    if missing:
        raise RuntimeError(f"Checksum manifest does not cover: {', '.join(sorted(missing))}")
    if set(COMMON_FILES) - shared:
        raise RuntimeError("Checksum manifest does not cover all shared runner and offline-guard files")
    return checked


def check_environment(selected: list[str]) -> dict[str, str]:
    needed = {package for key in selected for package in BENCHMARKS[key][1]}
    if needed and sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 or newer is required; the reference environment uses Python 3.12.")
    pins = dict(re.findall(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)",
                           (ROOT / "requirements.txt").read_text(), flags=re.MULTILINE))
    versions = {}
    problems = []
    for package in sorted(needed):
        try:
            version = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            problems.append(f"{package} is not installed")
            continue
        versions[package] = version
        if pins.get(package) != version:
            problems.append(f"{package}: installed {version}, expected {pins.get(package)}")
    if problems:
        raise RuntimeError("Dependency check failed:\n  " + "\n  ".join(problems)
                           + f"\nInstall the pinned environment: {sys.executable} -m pip install -r requirements.txt")
    return versions


def offline_environment() -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        if key.endswith("API_KEY") or key in {"OPENAI_API_BASE", "OPENAI_BASE_URL", "HF_TOKEN"}:
            env.pop(key)
    env.pop("JUDGE_AUDIT_GUARD_ACTIVE", None)
    # The guard is inherited by every Python subprocess, including legacy scripts.
    guard = str(ROOT / "tools" / "offline_guard")
    env.update(PYTHONPATH=guard, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               JUDGE_AUDIT_OFFLINE="1", HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1",
               OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               MPLBACKEND="Agg")
    return env


def verify_offline_guard(env: dict[str, str]) -> None:
    code = ("import os, socket; "
            "assert os.environ.get('JUDGE_AUDIT_GUARD_ACTIVE') == '1', 'Offline guard was not loaded'; "
            "assert socket.create_connection.__module__ == 'sitecustomize', 'Socket guard is inactive'")
    process = subprocess.run([sys.executable, "-B", "-c", code], env=env, capture_output=True, text=True)
    if process.returncode:
        raise RuntimeError("Offline-guard preflight failed:\n" + process.stderr.strip())


def validate_report(path: Path, benchmark: str) -> dict:
    if not path.is_file():
        raise RuntimeError("Benchmark did not produce reproduction.json")
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("benchmark") != benchmark or report.get("status") not in {"passed", "passed_with_differences"}:
        raise RuntimeError("Benchmark reported a failed or mismatched run")
    checks = report.get("checks")
    if not isinstance(checks, list) or not checks or any(c.get("passed") is not True for c in checks):
        raise RuntimeError("Benchmark checks are absent or did not all pass")
    if report.get("status") == "passed_with_differences" and not report.get("reference_differences"):
        raise RuntimeError("A run with differences must document reference_differences")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List the supported benchmarks and exit.")
    parser.add_argument("--benchmark", choices=["all", *BENCHMARKS], default="all")
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced",
                        help="Output parent directory (default: reproduced/). Each selected benchmark needs a new subdirectory.")
    parser.add_argument("--check", action="store_true", help="Verify release files and dependencies without running analyses.")
    args = parser.parse_args()
    if args.list:
        for key, (title, _) in BENCHMARKS.items():
            print(f"{key:18s} {title}")
        return 0
    selected = list(BENCHMARKS) if args.benchmark == "all" else [args.benchmark]
    try:
        count = verify_files(selected)
        versions = check_environment(selected)
        env = offline_environment()
        verify_offline_guard(env)
        print(f"Verified {count} release files; pinned analysis dependencies are available.", flush=True)
        if args.check:
            return 0
        output = args.output.expanduser().resolve()
        if output == ROOT:
            raise RuntimeError("Choose a separate output directory, such as reproduced/.")
        for protected in (ROOT / "benchmarks", ROOT / "results", ROOT / "docs", ROOT / "tools", ROOT / ".git"):
            if output == protected or protected in output.parents:
                raise RuntimeError("Choose an output directory outside the packaged source and reference results.")
        for key in selected:
            destination = output / key
            if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
                raise RuntimeError(f"Output already exists: {destination}\nUse --output with a new directory to keep both runs.")
            if (output / f"{key}.log").exists():
                raise RuntimeError(f"Log already exists: {output / (key + '.log')}; choose a new --output directory.")
        summary_path = output / f"reproduction-{args.benchmark}.json"
        if summary_path.exists():
            raise RuntimeError(f"Run report already exists: {summary_path}; choose a new --output directory.")
        output.mkdir(parents=True, exist_ok=True)
        run = {"started_at": datetime.now(timezone.utc).isoformat(), "python": sys.version,
               "dependencies": versions, "offline": True, "benchmarks": {}, "status": "running"}
        # A per-selection report avoids replacing the record of a different benchmark run.
        failed = False
        differences = False
        for key in selected:
            destination = output / key
            script = ROOT / "benchmarks" / key / "reproduce.py"
            # Logs stay outside the benchmark destination, which can require an empty directory.
            log_path = output / f"{key}.log"
            print(f"[{key}] Reanalyzing saved outputs...", flush=True)
            try:
                with log_path.open("x", encoding="utf-8") as log:
                    proc = subprocess.run([sys.executable, "-B", str(script), "--output", str(destination)],
                                          cwd=script.parent, env=env, stdout=log, stderr=subprocess.STDOUT)
                if proc.returncode:
                    raise RuntimeError(f"Analysis exited with code {proc.returncode}")
                report = validate_report(destination / "reproduction.json", key)
                reference_differences = report.get("reference_differences", [])
                if reference_differences:
                    differences = True
                run["benchmarks"][key] = {"status": report["status"], "checks": len(report["checks"]),
                                           "reference_differences": reference_differences,
                                           "report": str(destination / "reproduction.json")}
                label = f"PASS with {len(reference_differences)} documented reference differences" if reference_differences else "PASS"
                print(f"[{key}] {label} ({len(report['checks'])} checks). Results: {destination}", flush=True)
            except Exception as exc:
                failed = True
                run["benchmarks"][key] = {"status": "failed", "error": str(exc), "log": str(log_path)}
                print(f"[{key}] FAIL: {exc}. See {log_path}", file=sys.stderr, flush=True)
            run["status"] = "failed" if failed else "running"
            summary_path.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
        run["finished_at"] = datetime.now(timezone.utc).isoformat()
        run["status"] = "failed" if failed else ("passed_with_differences" if differences else "passed")
        summary_path.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
        print(f"Run report: {summary_path}")
        return 1 if failed else 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
