"""Restore the immutable raw ledger into a caller-owned temporary directory."""
import gzip
import hashlib
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

ARCHIVE = Path(__file__).resolve().parent / "records/study.sqlite3.gz"
EXPECTED_SHA256 = "9fcf0b5015e737f53e34da4f8d5d859debaddd705b96dc57b4374fab777e1cca"


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def restore_database(destination):
    """Create a verified database at a new path; never overwrite an existing file."""
    destination = Path(destination)
    try:
        target = destination.open("xb")
    except FileExistsError:
        raise ValueError(f"Database destination already exists: {destination}") from None
    try:
        with gzip.open(ARCHIVE, "rb") as source, target:
            shutil.copyfileobj(source, target)
        if digest(destination) != EXPECTED_SHA256:
            raise ValueError("The restored ledger failed its original SHA-256 check.")
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return destination


@contextmanager
def temporary_database():
    with TemporaryDirectory(prefix="fc_rewardbench_ledger_") as temporary:
        yield restore_database(Path(temporary) / "study.sqlite3")
