import argparse
import csv
from pathlib import Path, PureWindowsPath

from download_sources import checksum

TABLES = Path(__file__).resolve().parent / "tables"
DATA = Path("/inputs") if Path("/inputs").is_dir() else TABLES.parents[1] / "data"


def read_table(name):
    with (TABLES / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, observed {actual}")


def verify_trip(path, item):
    from fastparquet import ParquetFile, parquet_thrift

    period = item["period"]
    trips = ParquetFile(str(path))
    check("footer rows", trips.count(), int(item["row_count"]))
    check("row groups", len(trips.row_groups), int(item["row_groups"]))

    schema = {
        row["column_name"]: row["actual_type"]
        for row in read_table("04_schema_comparison.csv")
        if row["period"] == period and row["actual_type"] != "N/A"
    }
    check("column names", sorted(trips.columns), sorted(schema))
    types = parquet_thrift.Type
    physical_types = {
        "int32": types.INT32,
        "int64": types.INT64,
        "double": types.DOUBLE,
        "timestamp[us]": types.INT64,
        "string": types.BYTE_ARRAY,
        "large_string": types.BYTE_ARRAY,
    }
    for field in trips.fmd.schema[1:]:
        name = field.name
        if schema[name] != "null":
            check(name, field.type, physical_types[schema[name]])

    rows = negative = zero_distance = 0
    for group in trips.iter_row_groups(columns=["total_amount", "trip_distance"]):
        rows += len(group)
        negative += int((group["total_amount"] < 0).sum())
        zero_distance += int((group["trip_distance"] == 0).sum())

    counts = {
        row["check"]: row["duckdb_count"]
        for row in read_table("verification.csv")
        if row["period"] == period
    }
    check("rows scanned", rows, int(item["row_count"]))
    check("negative total", negative, int(counts["Negative monetary value: total_amount"]))
    check("zero distance", zero_distance, int(counts["Zero distance"]))
    print(f"{period} | {rows:,} rows | {negative:,} negative totals | {zero_distance:,} zero distances")
    return rows


def verify_sources(hash_only):
    inventory = read_table("01_source_inventory.csv")
    rows = 0
    for item in inventory:
        relative = PureWindowsPath(item["filename"]).parts[1:]
        path = DATA.joinpath(*relative)
        if not path.is_file():
            raise FileNotFoundError(path)
        check(path.name, path.stat().st_size, int(item["file_size_bytes"]))
        check(path.name, checksum(path), item["sha256"])
        if item["format"] == "Parquet" and not hash_only:
            rows += verify_trip(path, item)
    print(f"PASS | {len(inventory)} files matched by size and SHA-256")
    if not hash_only:
        print(f"PASS | {rows:,} rows | schema and two anomaly counts per Parquet file")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hash-only", action="store_true")
    verify_sources(parser.parse_args().hash_only)
