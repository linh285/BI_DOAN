from collections import Counter
from csv import DictWriter
from hashlib import sha256
from pathlib import Path
import argparse

import numpy as np
from fastparquet import ParquetFile


MONTHS = [f"{year}-{month:02d}" for year in range(2023, 2026) for month in range(1, 13)]


def checksum(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
    return digest.hexdigest()


def month_ids(column):
    dates = column.to_numpy().astype("datetime64[M]")
    index = (dates - np.datetime64("2023-01", "M")).astype("int64")
    return np.where((index >= 0) & (index < len(MONTHS)), index, len(MONTHS))


def scan(path, totals):
    parquet = ParquetFile(str(path))
    columns = ["tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count", "total_amount"]
    rows = gross = negative = 0
    for group in parquet.iter_row_groups(columns=columns):
        amount = group["total_amount"].to_numpy(dtype="float64")
        if not np.isfinite(amount).all():
            raise ValueError(f"Missing or nonfinite total in {path.name}")
        cents = np.rint(100 * amount).astype("int64")
        rows += len(group)
        gross += int(cents[cents > 0].sum())
        negative += int(cents[cents < 0].sum())
        pickup = month_ids(group["tpep_pickup_datetime"])
        dropoff = month_ids(group["tpep_dropoff_datetime"])
        passengers = group["passenger_count"]
        samples = {
            "pickups": np.bincount(pickup),
            "dropoffs": np.bincount(dropoff),
            "passengers": np.bincount(
                pickup, weights=passengers.fillna(0).to_numpy(dtype="float64")
            ),
            "known": np.bincount(pickup, weights=passengers.notna().to_numpy(dtype="float64")),
            "net_cents": np.bincount(pickup, weights=cents),
        }
        for field, counts in samples.items():
            for i, value in enumerate(counts):
                totals[i][field] += int(value)
    if rows != parquet.count():
        raise ValueError(f"Row count mismatch in {path.name}")
    return dict(
        month=path.stem[-7:],
        rows=rows,
        gross_cents=gross,
        negative_cents=negative,
        net_cents=gross + negative,
        sha256=checksum(path),
    )


def write_controls(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def verify_sources(inputs, output):
    labels = MONTHS + ["Outside"]
    totals = [Counter() for month in labels]
    files = []
    for month in MONTHS:
        name = f"yellow_tripdata_{month}.parquet"
        paths = [folder / name for folder in inputs if (folder / name).is_file()]
        if len(paths) != 1:
            raise ValueError(f"Expected one copy of {name}, found {len(paths)}")
        row = scan(paths[0], totals)
        files.append(row)
        print(month, row["rows"], row["net_cents"], flush=True)

    events = [dict(month=month, **counts) for month, counts in zip(labels, totals)]
    rows = sum(file["rows"] for file in files)
    if rows != sum(event["pickups"] for event in events) or rows != sum(
        event["dropoffs"] for event in events
    ):
        raise ValueError("Event coverage mismatch")
    if sum(file["net_cents"] for file in files) != sum(event["net_cents"] for event in events):
        raise ValueError("Revenue mismatch")
    output.mkdir(parents=True, exist_ok=True)
    write_controls(output / "source_controls.csv", files)
    write_controls(output / "event_controls.csv", events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, default=Path("/runtime/controls"))
    args = parser.parse_args()
    verify_sources(args.inputs, args.output)
