from io import StringIO

from fastparquet import ParquetFile

from utils.audit import tracked, check, event, transaction
from utils.files import source_path

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer

COLUMNS = {
    "VendorID": "vendor_id",
    "tpep_pickup_datetime": "pickup_ts",
    "tpep_dropoff_datetime": "dropoff_ts",
    "passenger_count": "passenger_count",
    "trip_distance": "trip_distance",
    "RatecodeID": "rate_code",
    "store_and_fwd_flag": "store_and_fwd_flag",
    "PULocationID": "pickup_location_id",
    "DOLocationID": "dropoff_location_id",
    "payment_type": "payment_type",
}
AMOUNTS = [
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
    "airport_fee",
    "cbd_congestion_fee",
]


def copy_trips(cursor, path, month, file_id):
    parquet = ParquetFile(str(path))
    actual = set(parquet.columns)
    alias = "Airport_fee" in actual
    if alias and "airport_fee" in actual:
        raise ValueError("Conflicting airport fee columns")
    expected = set(COLUMNS) | set(AMOUNTS)
    if month < "2025-01":
        expected.remove("cbd_congestion_fee")
    if {"airport_fee" if c == "Airport_fee" else c for c in actual} != expected:
        raise ValueError("Unexpected trip schema")
    cursor.execute("truncate staging.yellow_trip")
    fields = ["source_month", "file_id", "row_ordinal", *COLUMNS.values(), *AMOUNTS]
    statement = f"copy staging.yellow_trip({','.join(fields)}) from stdin with (format csv)"
    offset = 0
    for group in parquet.iter_row_groups():
        group.rename(columns={**COLUMNS, "Airport_fee": "airport_fee"}, inplace=True)
        if "cbd_congestion_fee" not in group:
            group["cbd_congestion_fee"] = None
        for start in range(0, len(group), 16384):
            rows = group.iloc[start : start + 16384].copy()
            rows["source_month"] = month + "-01"
            rows["file_id"] = file_id
            rows["row_ordinal"] = range(offset + 1, offset + len(rows) + 1)
            for field in ("vendor_id", "pickup_location_id", "dropoff_location_id", "payment_type"):
                rows[field] = rows[field].astype("Int64")
            stream = StringIO()
            rows.to_csv(
                stream,
                columns=fields,
                index=False,
                header=False,
                date_format="%Y-%m-%d %H:%M:%S.%f",
            )
            stream.seek(0)
            cursor.copy_expert(statement, stream)
            offset += len(rows)
    if offset != parquet.count():
        raise ValueError("Incomplete Parquet scan")
    return offset, alias


@transformer
def stage_trips(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "stage_trips"):
        file_id = ctx["files"][0]
        with transaction() as cursor:
            path = source_path(cursor, file_id)
            count, alias = copy_trips(cursor, path, ctx["month"], file_id)
            cursor.execute("analyze staging.yellow_trip")
            check(cursor, ctx["job"], "alias", 1, int(alias))
            event(cursor, ctx["job"], "stage_trips", "copy", count=count)
    return ctx
