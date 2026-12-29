import csv
import sys

import numpy as np
import psycopg2
from fastparquet import ParquetFile

source = ParquetFile("/inputs/yellow_tripdata_2018-05.parquet")
fields = ["tpep_pickup_datetime", "PULocationID", "VendorID", "total_amount"]
connection = psycopg2.connect("")
with connection.cursor() as cursor:
    cursor.execute("select location_id,borough from dds.dim_zone where location_id is not null")
    lookup = dict(cursor.fetchall())
connection.close()
out = csv.writer(sys.stdout)
out.writerow(["day", "hour", "borough", "provider", "trips", "net"])
processed = 0
for batch in source.iter_row_groups(columns=fields):
    if batch.total_amount.isna().any():
        raise ValueError("Missing historical total amount")
    batch["time"] = batch.tpep_pickup_datetime.dt.floor("h")
    batch["borough"] = batch.PULocationID.map(lookup)
    if batch.borough.isna().any():
        raise ValueError("Unknown historical pickup location")
    batch["cents"] = np.rint(batch.total_amount * 100).astype("int64")
    grouped = batch.groupby(["time", "borough", "VendorID"]).cents.agg(["size", "sum"])
    if grouped["size"].sum() != len(batch):
        raise ValueError("Incomplete historical row group")
    processed += len(batch)
    for (time, zone, provider), record in grouped.iterrows():
        out.writerow(
            [
                time.date(),
                time.hour,
                zone,
                provider,
                int(record["size"]),
                format(int(record["sum"]) / 100, ".2f"),
            ]
        )
if processed != source.count():
    raise ValueError("Incomplete historical file")
