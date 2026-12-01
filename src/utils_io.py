"""Helpers for streaming the (very large) raw JSON-lines files line by line."""
import gzip
from pathlib import Path

try:
    import orjson                      # optional: 3-5x faster than the json module
    loads = orjson.loads
except ImportError:                    # falls back to the standard library
    import json
    loads = json.loads

from config import DATA_RAW


def find_raw_file(stem: str) -> Path:
    """Return data/raw/<stem>.jsonl.gz, or the unzipped .jsonl if that is what exists."""
    for suffix in (".jsonl.gz", ".jsonl"):
        path = DATA_RAW / f"{stem}{suffix}"
        if path.exists():
            return path
    raise FileNotFoundError(
        f"Could not find {stem}.jsonl.gz (or .jsonl) in {DATA_RAW}. "
        "Download it from the Amazon Reviews 2023 page first (see README).")


def open_lines(path: Path):
    """Open .jsonl or .jsonl.gz for line-by-line reading in binary mode.

    Binary mode is faster than text mode, and orjson/json accept bytes directly.
    Nothing is loaded into memory up front: we pull one line at a time.
    """
    if path.suffix == ".gz":
        return gzip.open(path, "rb")
    return open(path, "rb", buffering=4 * 1024 * 1024)
