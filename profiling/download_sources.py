import argparse
import concurrent.futures
import csv
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import shutil
import time
import urllib.request
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"
MANIFEST = Path(__file__).with_name("download_manifest.json")
BASE_URL = "https://d37ci6vzurychx.cloudfront.net"


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_zones(directory=DATA):
    directory = Path(directory)
    inventory = MANIFEST.parent / "tables/01_source_inventory.csv"
    with inventory.open(encoding="utf-8-sig") as stream:
        references = [r for r in csv.DictReader(stream) if r["source"].startswith("Taxi Zone")]
    archive = None
    for row in references:
        name = PureWindowsPath(row["filename"]).name
        target = directory / name if name.endswith(".csv") else directory / "taxi_zones" / name
        if target.exists():
            if checksum(target) != row["sha256"]:
                raise ValueError(f"Local reference changed: {name}")
            continue
        if name.endswith(".csv"):
            with urllib.request.urlopen(BASE_URL + "/misc/taxi_zone_lookup.csv", timeout=60) as response:
                content = response.read()
        else:
            if archive is None:
                with urllib.request.urlopen(BASE_URL + "/misc/taxi_zones.zip", timeout=60) as response:
                    archive = response.read()
            with ZipFile(io.BytesIO(archive)) as source:
                content = source.read("taxi_zones/" + name)
        if hashlib.sha256(content).hexdigest() != row["sha256"]:
            raise ValueError(f"TLC reference differs from the archived version: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(content)


def fetch(record):
    name = Path(record["filename"]).name
    url = BASE_URL + "/trip-data/" + name
    target = DATA / name
    if target.exists():
        if checksum(target) != record["sha256"]:
            raise ValueError(f"Local file differs from the archived source: {name}")
        print("Verified", name, flush=True)
        return

    if shutil.disk_usage(DATA).free < 2_000_000_000:
        raise RuntimeError("At least 2 GB free disk required before downloading")
    part = target.with_suffix(".parquet.part")
    for attempt in range(4):
        offset = part.stat().st_size if part.exists() else 0
        headers = {"Range": f"bytes={offset}-"} if 0 < offset < record.get("bytes", 0) else {}
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                with part.open("ab" if response.status == 206 else "wb") as out:
                    shutil.copyfileobj(response, out, 1024 * 1024)
            if "bytes" not in record or part.stat().st_size == record["bytes"]:
                break
        except OSError:
            if attempt == 3:
                raise
        time.sleep(2)
    if checksum(part) != record["sha256"]:
        raise ValueError(f"Download differs from the archived source: {name}")
    if target.exists():
        raise FileExistsError(target)
    part.rename(target)
    print("Downloaded", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--full", action="store_true")
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    fetch_zones()
    records = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.demo:
        months = {"2023-01", "2024-12", "2025-05"}
        records = [r for r in records if Path(r["filename"]).stem[-7:] in months]
    if args.full:
        records = [r for r in records if "2018-05" in r["filename"]]
        with (DATA.parent / "docs/evidence/source_controls.csv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                name = f"yellow_tripdata_{row['month']}.parquet"
                records.append({"filename": name, "sha256": row["sha256"]})
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(fetch, records))
