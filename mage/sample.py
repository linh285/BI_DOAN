import argparse
from pathlib import Path

import pandas as pd
from fastparquet import ParquetFile, write

from utils.files import trip_file
from utils.months import month_start


def make_sample(month, size):
    month_start(month)
    source = trip_file(month)
    name = source.name
    parquet = ParquetFile(str(source))
    print(month, parquet.count(), "rows in", len(parquet.row_groups), "groups", flush=True)
    folder = Path("/runtime/samples")
    folder.mkdir(exist_ok=True)
    total = parquet.count()
    if not 0 < size <= total:
        raise ValueError("Invalid sample size")
    positions = [index * total // size for index in range(size)]
    pieces = []
    offset = 0
    for group in parquet.iter_row_groups():
        indices = [i - offset for i in positions if offset <= i < offset + len(group)]
        pieces.append(group.iloc[indices].copy())
        offset += len(group)
        del group
    sample = pd.concat(pieces, ignore_index=True)
    if len(sample) != size:
        raise ValueError("Incomplete sample")
    write(str(folder / name), sample, write_index=False, row_group_offsets=5000)
    print(month, "sample rows", size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("months", nargs="+")
    parser.add_argument("--rows", type=int, default=20000)
    args = parser.parse_args()
    for month in args.months:
        make_sample(month, args.rows)
