"""Restore and verify the original SQLite ledger from its GitHub-sized gzip archive."""
import gzip
import hashlib
import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

DATABASE = Path(__file__).resolve().parent / "study/study.sqlite3"
ARCHIVE = DATABASE.with_suffix(DATABASE.suffix + ".gz")
EXPECTED_SHA256 = "9fcf0b5015e737f53e34da4f8d5d859debaddd705b96dc57b4374fab777e1cca"


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def ensure_database():
    if DATABASE.exists():
        if digest(DATABASE) != EXPECTED_SHA256:
            raise ValueError("The local study.sqlite3 differs from the archived experiment ledger.")
        return DATABASE

    with NamedTemporaryFile(prefix=".study-", suffix=".sqlite3", dir=DATABASE.parent, delete=False) as file:
        staged = Path(file.name)
    try:
        with gzip.open(ARCHIVE, "rb") as source, staged.open("wb") as target:
            shutil.copyfileobj(source, target)
        if digest(staged) != EXPECTED_SHA256:
            raise ValueError("The restored SQLite ledger failed its original SHA-256 check.")
        os.replace(staged, DATABASE)
    finally:
        staged.unlink(missing_ok=True)
    return DATABASE


if __name__ == "__main__":
    print(f"Verified raw database at {ensure_database()}")
