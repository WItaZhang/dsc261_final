"""Checks for the submission runner's integrity and offline guarantees."""
import contextlib
import hashlib
import io
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("entrypoint", ROOT / "reproduce.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ReproductionContractTests(unittest.TestCase):
    def test_modified_input_fails_integrity_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "benchmarks" / "llmbar" / "records" / "judgments.jsonl"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"original judgments\n")
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            (root / "checksums.sha256").write_text(f"{sha}  {path.relative_to(root).as_posix()}\n")
            with patch.object(runner, "ROOT", root), patch.object(runner, "COMMON_FILES", ()):
                self.assertEqual(runner.verify_files(["llmbar"]), 1)
                path.write_bytes(b"changed judgments\n")
                with self.assertRaisesRegex(RuntimeError, "changed release file"):
                    runner.verify_files(["llmbar"])

    def test_absent_benchmark_cannot_pass_integrity_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "checksums.sha256").write_text("")
            with patch.object(runner, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, "does not cover"):
                    runner.verify_files(["llmbar"])

    def test_claiming_pass_without_successful_checks_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "reproduction.json"
            for checks in ([], [{"name": "accuracy", "passed": False}]):
                path.write_text(json.dumps({"benchmark": "llmbar", "status": "passed", "checks": checks}))
                with self.assertRaises(RuntimeError):
                    runner.validate_report(path, "llmbar")

    def test_child_python_network_is_disabled(self):
        code = "import socket; socket.create_connection(('127.0.0.1', 9), timeout=1)"
        process = subprocess.run([sys.executable, "-c", code], env=runner.offline_environment(),
                                 capture_output=True, text=True)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("Network access is disabled", process.stderr)

    def test_reference_differences_must_be_disclosed(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "reproduction.json"
            report = {"benchmark": "llmbar", "status": "passed_with_differences",
                      "checks": [{"name": "record count", "passed": True}]}
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(RuntimeError, "reference_differences"):
                runner.validate_report(path, "llmbar")
            report["reference_differences"] = [{"metric": "example", "reference": 1, "recomputed": 2,
                                               "reason": "Explicitly documented discrepancy."}]
            path.write_text(json.dumps(report))
            self.assertEqual(runner.validate_report(path, "llmbar")["status"], "passed_with_differences")

    def test_missing_offline_guard_cannot_be_reported_as_offline(self):
        with tempfile.TemporaryDirectory() as temporary:
            env = runner.offline_environment()
            env["PYTHONPATH"] = temporary
            with self.assertRaisesRegex(RuntimeError, "Offline-guard preflight failed"):
                runner.verify_offline_guard(env)

    def test_existing_log_is_rejected_before_any_benchmark_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            log = output / "mtbench.log"
            log.write_text("keep this earlier log")
            with patch.object(sys, "argv", ["reproduce.py", "--output", str(output)]), \
                 patch.object(runner, "verify_files", return_value=1), \
                 patch.object(runner, "check_environment", return_value={}), \
                 patch.object(runner, "verify_offline_guard"), \
                 patch.object(runner.subprocess, "run") as launch, \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(runner.main(), 1)
                launch.assert_not_called()
            self.assertEqual(log.read_text(), "keep this earlier log")

    def test_direct_entries_preserve_existing_output(self):
        for key in ("mtbench", "epitome"):
            with self.subTest(benchmark=key), tempfile.TemporaryDirectory() as temporary:
                marker = Path(temporary) / "analysis.log"
                marker.write_text("keep this previous result")
                process = subprocess.run([sys.executable, "-B", str(ROOT / "benchmarks" / key / "reproduce.py"),
                                          "--output", temporary], env=runner.offline_environment(),
                                         capture_output=True, text=True)
                self.assertNotEqual(process.returncode, 0)
                self.assertIn("new or empty", process.stderr)
                self.assertEqual(marker.read_text(), "keep this previous result")


if __name__ == "__main__":
    unittest.main()
