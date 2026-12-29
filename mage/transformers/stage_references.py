import csv
import json
from decimal import Decimal

import shapefile
from psycopg2 import Binary
from pyproj import CRS, Transformer
from shapely.geometry import mapping, shape
from shapely.ops import transform

from utils.files import source_path


from utils.audit import tracked, transaction
from utils.dbt import dbt

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


def stage_zones(cursor, lookup_id, shape_id):
    cursor.execute("truncate staging.zone_lookup, staging.zone_shape, work.geometry")
    lookup = source_path(cursor, lookup_id)
    with lookup.open(encoding="utf-8-sig", newline="") as handle:
        records = csv.reader(handle, strict=True)
        next(records)
        for ordinal, row in enumerate(records, 1):
            cursor.execute(
                """
                insert into staging.zone_lookup(file_id,row_ordinal,location_id,borough,zone_name,service_zone)
                values (%s,%s,%s,%s,%s,%s)
            """,
                (lookup_id, ordinal, *row),
            )
    path = source_path(cursor, shape_id)
    crs = CRS.from_wkt(path.with_suffix(".prj").read_text())
    if crs.to_epsg() != 2263:
        raise ValueError("Expected EPSG:2263")
    project = Transformer.from_crs(crs, 4326, always_xy=True)
    with shapefile.Reader(
        str(path.with_suffix(".shp")), encoding=path.read_text().strip()
    ) as reader:
        if reader.numShapes != len(reader):
            raise ValueError("Unaligned DBF and SHP")
        for index in range(len(reader)):
            record = reader.record(index).as_dict()
            native = shape(reader.shape(index).__geo_interface__)
            valid = (
                native.is_valid
                and not native.is_empty
                and native.geom_type in ("Polygon", "MultiPolygon")
            )
            cursor.execute(
                """
                insert into staging.zone_shape(file_id,row_ordinal,object_id,location_id,borough,zone_name,
                    shape_leng,shape_area,geometry_wkb,native_srid,geometry_valid)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,2263,%s)
            """,
                (
                    shape_id,
                    index + 1,
                    record["OBJECTID"],
                    record["LocationID"],
                    record["borough"],
                    record["zone"],
                    Decimal(str(record["Shape_Leng"])),
                    Decimal(str(record["Shape_Area"])),
                    Binary(native.wkb),
                    valid,
                ),
            )
            if valid:
                geo = transform(project.transform, native)
                if geo.is_valid and not geo.is_empty:
                    cursor.execute(
                        "insert into work.geometry values (%s,%s,%s)",
                        (shape_id, index + 1, json.dumps(mapping(geo), allow_nan=False)),
                    )


@transformer
def stage_references(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "stage_references"):
        dbt(ctx, "seed")
        with transaction() as cursor:
            stage_zones(cursor, *ctx["files"][1:])
    return ctx
