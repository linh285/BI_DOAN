import csv
import hashlib
import json
import shutil
from pathlib import Path

from fastparquet import ParquetFile
from profiling.download_sources import fetch_zones
from profiling.monthly import ensure_month, expected_checksums

INPUT = Path("/inputs")
DOWNLOADS = Path("/runtime/downloads")
ARCHIVE = Path("/runtime/archive")
SHAPE_PARTS = ("cpg", "dbf", "prj", "shp", "shx")


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def archive(paths):
    hashes = {path.name.lower(): checksum(path) for path in paths}
    if len(paths) == 1:
        digest = hashes[paths[0].name.lower()]
    else:
        manifest = "".join(f"{hashes[name]}  {name}\n" for name in sorted(hashes))
        digest = hashlib.sha256(manifest.encode()).hexdigest()
    folder = ARCHIVE / digest
    folder.mkdir(parents=True, exist_ok=True)
    for path in paths:
        target = folder / path.name
        if not target.exists():
            pending = target.with_suffix(target.suffix + ".part")
            shutil.copyfile(path, pending)
            if checksum(pending) != hashes[path.name.lower()]:
                raise ValueError("Source changed during archive")
            pending.replace(target)
        if checksum(target) != hashes[path.name.lower()]:
            raise ValueError("Archived object failed integrity check")
    return folder / paths[0].name, digest, hashes


def register(cursor, kind, paths, month=None):
    import shapefile

    path, digest, parts = archive(paths)
    if kind == "yellow_trip":
        parquet = ParquetFile(str(path))
        count = parquet.count()
        schema = str(parquet.schema)
    elif kind == "lookup":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = csv.reader(handle, strict=True)
            schema = next(rows)
            if schema != ["LocationID", "Borough", "Zone", "service_zone"]:
                raise ValueError("Unexpected zone lookup header")
            count = sum(1 for row in rows)
    else:
        with shapefile.Reader(str(path.with_suffix(".shp"))) as shapes:
            count = len(shapes)
            schema = [shapes.fields, path.with_suffix(".prj").read_text()]
    signature = hashlib.sha256(json.dumps(schema).encode()).hexdigest()
    cursor.execute(
        """
        insert into staging.source_file(source_kind,source_month,source_uri,sha256,
            byte_count,expected_rows,schema_signature,source_metadata)
        values (%s,%s,%s,%s,%s,%s,%s,%s)
        on conflict (source_kind,source_month,sha256) do nothing
    """,
        (
            kind,
            month,
            str(path),
            digest,
            sum(p.stat().st_size for p in paths),
            count,
            signature,
            json.dumps({"parts": parts, "schema": schema}),
        ),
    )
    cursor.execute(
        """
        select file_id from staging.source_file where source_kind=%s
          and source_month is not distinct from %s::date and sha256=%s
    """,
        (kind, month, digest),
    )
    file_id = cursor.fetchone()[0]
    cursor.execute(
        """
        insert into audit.file_manifest(file_id,source_kind,source_month,archive_uri,
            sha256,expected_rows,schema_signature)
        select file_id,source_kind,source_month,source_uri,sha256,expected_rows,schema_signature
        from staging.source_file where file_id=%s on conflict(file_id) do nothing
    """,
        (file_id,),
    )
    return file_id


def trip_file(month):
    name = f"yellow_tripdata_{month}.parquet"
    folder = INPUT if (INPUT / name).exists() else DOWNLOADS
    return ensure_month(month, folder, expected_checksums().get(month))


def register_inputs(cursor, month, sample):
    if sample:
        trip = Path("/runtime/samples") / f"yellow_tripdata_{month}.parquet"
    else:
        trip = trip_file(month)
    references = INPUT
    if not (references / "taxi+_zone_lookup.csv").exists() or not (references / "taxi_zones").exists():
        references = DOWNLOADS
        fetch_zones(references)
    base = references / "taxi_zones" / "taxi_zones"
    return (
        register(cursor, "yellow_trip", [trip], month + "-01"),
        register(cursor, "lookup", [references / "taxi+_zone_lookup.csv"]),
        register(cursor, "shape", [base.with_suffix("." + ext) for ext in SHAPE_PARTS]),
    )


def source_path(cursor, file_id):
    cursor.execute("select archive_uri from audit.file_manifest where file_id=%s", (file_id,))
    path = Path(cursor.fetchone()[0])
    files = (
        [path.with_suffix("." + ext) for ext in SHAPE_PARTS] if path.suffix == ".cpg" else [path]
    )
    if archive(files)[1] != path.parent.name:
        raise ValueError("Source checksum changed")
    return path
