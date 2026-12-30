from __future__ import annotations

import csv
from http.client import IncompleteRead
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile
import time
from urllib.error import HTTPError, URLError
import urllib.request

if __package__:
    from .download_sources import BASE_URL, checksum
else:
    from download_sources import BASE_URL, checksum

CONTROLS = Path(__file__).resolve().parents[1] / "docs/evidence/source_controls.csv"


def expected_checksums() -> dict[str, str]:
    with CONTROLS.open(encoding="utf-8-sig", newline="") as stream:
        return {row["month"]: row["sha256"] for row in csv.DictReader(stream)}


def validate_file(path: Path, expected_sha: str | None):
    size = path.stat().st_size
    if size < 13:
        raise ValueError(f"Truncated Parquet file: {path.name}")
    with path.open("rb") as stream:
        header = stream.read(4)
        stream.seek(-8, os.SEEK_END)
        footer_size = int.from_bytes(stream.read(4), "little")
        trailer = stream.read(4)
    if header != b"PAR1" or trailer != b"PAR1" or not 0 < footer_size <= size - 12:
        raise ValueError(f"Invalid Parquet header or footer: {path.name}")
    if expected_sha is not None and checksum(path) != expected_sha:
        raise ValueError(f"SHA-256 mismatch: {path.name}")


def download_month(url: str, pending: Path):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                length = int(response.headers.get("Content-Length", "0"))
                if response.status != 200 or length <= 0:
                    raise ValueError(f"Expected a full file with a Content-Length: {url}")
                with pending.open("wb") as stream:
                    shutil.copyfileobj(response, stream, 1024 * 1024)
                if pending.stat().st_size != length:
                    raise ConnectionError(f"Incomplete download: {url}")
            return
        except HTTPError as error:
            if error.code == 404:
                raise FileNotFoundError(f"TLC file unavailable: {url}") from error
            if error.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError, ConnectionError, IncompleteRead):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def ensure_month(month: str, directory: Path, expected_sha: str | None = None) -> Path:
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise ValueError("Expected YYYY-MM")
    target = Path(directory) / f"yellow_tripdata_{month}.parquet"
    if target.exists():
        validate_file(target, expected_sha)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(target.parent).free < 2_000_000_000:
        raise RuntimeError("At least 2 GB free disk required before downloading")
    with NamedTemporaryFile(dir=target.parent, prefix=target.name + ".", suffix=".part", delete=False) as stream:
        pending = Path(stream.name)
    try:
        download_month(f"{BASE_URL}/trip-data/{target.name}", pending)
        validate_file(pending, expected_sha)
        if os.name == "nt":
            pending.rename(target)
        else:
            os.link(pending, target)
    finally:
        pending.unlink(missing_ok=True)
    return target
