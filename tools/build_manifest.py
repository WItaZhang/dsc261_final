#!/usr/bin/env python3
"""Update release checksums after an intentional change to the packaged artifacts."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = [ROOT / name for name in ("reproduce.py", "requirements.txt", "requirements.in",
                                      "tools/offline_guard/sitecustomize.py")]
    for directory in ("benchmarks", "results"):
        paths.extend(path for path in (ROOT / directory).rglob("*")
                     if path.is_file() and "__pycache__" not in path.parts
                     and path.suffix not in (".pyc", ".sqlite3") and path.name != ".DS_Store")
    lines = []
    for path in sorted(paths):
        sha = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(block)
        lines.append(f"{sha.hexdigest()}  {path.relative_to(ROOT).as_posix()}")
    (ROOT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Recorded {len(lines)} release files.")


if __name__ == "__main__":
    main()
