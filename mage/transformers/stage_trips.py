from io import StringIO

from fastparquet import ParquetFile

from utils.audit import tracked, check, event, transaction
from utils.files import source_path
from utils.schema_validation import convert_batch, load_contract, parquet_types, validate_schema

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


def copy_trips(cursor, path, month, file_id):
    parquet = ParquetFile(str(path))
    contract = load_contract()
    columns = contract["columns"]
    mapping = validate_schema(parquet_types(parquet), contract, month)
    alias = "airport_fee" not in mapping
    cursor.execute("truncate staging.yellow_trip")
    fields = ["source_month", "file_id", "row_ordinal", *columns]
    statement = f"copy staging.yellow_trip({','.join(fields)}) from stdin with (format csv)"
    offset = 0
    for group in parquet.iter_row_groups(columns=list(mapping)):
        group.rename(columns=mapping, inplace=True)
        for start in range(0, len(group), 16384):
            rows = group.iloc[start : start + 16384].copy()
            rows["source_month"] = month + "-01"
            rows["file_id"] = file_id
            rows["row_ordinal"] = range(offset + 1, offset + len(rows) + 1)
            convert_batch(rows, columns)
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
