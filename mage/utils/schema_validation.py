import re
from pathlib import Path

import pandas as pd
import yaml


CONTRACT = Path(__file__).resolve().parents[1] / "config" / "yellow_trip_schema.yml"


def load_contract():
    schema = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    for name, rule in schema["columns"].items():
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise ValueError(f"Invalid staging column: {name}")
        if rule["cast"] not in ("integer", "numeric", "double", "string", "timestamp"):
            raise ValueError(f"Unknown conversion for {name}: {rule['cast']}")
    return schema


def parquet_types(parquet):
    from fastparquet import parquet_thrift

    types = parquet_thrift.Type
    physical = {
        types.INT32: "int32",
        types.INT64: "int64",
        types.FLOAT: "float",
        types.DOUBLE: "double",
    }
    actual = {}
    for field in parquet.fmd.schema[1:]:
        name = field.name
        if name in actual or field.type is None:
            raise ValueError(f"Duplicate or nested Parquet column: {name}")
        if field.type == types.INT64 and pd.api.types.is_datetime64_dtype(parquet.dtypes[name]):
            actual[name] = "timestamp"
        elif field.type == types.BYTE_ARRAY and field.converted_type == parquet_thrift.ConvertedType.UTF8:
            actual[name] = "string"
        elif field.converted_type is None and field.logicalType is None:
            actual[name] = physical.get(field.type, "unsupported")
        else:
            actual[name] = "unsupported logical type"
    return actual


def validate_schema(actual, contract, month):
    mapping = {}
    errors = []
    for target, rule in contract["columns"].items():
        if month < rule.get("required_from", ""):
            continue
        source = rule.get("source", target)
        matches = [name for name in [source, *rule.get("aliases", [])] if name in actual]
        if not matches:
            errors.append(f"missing {source}")
            continue
        name = matches[0]
        if len(matches) > 1 or name in mapping:
            errors.append(f"conflicting columns for {target}: {matches}")
            continue
        mapping[name] = target
        if actual[name] not in rule["accepted_types"]:
            errors.append(f"{name}: expected {rule['accepted_types']}, got {actual[name]}")
    for name in sorted(set(actual) - set(mapping)):
        allowed = contract.get("archive_only", {}).get(name)
        if not allowed:
            errors.append(f"unexpected {name}")
        elif actual[name] not in allowed:
            errors.append(f"{name}: expected {allowed}, got {actual[name]}")
    if errors:
        raise ValueError(f"Trip schema {month}: " + "; ".join(errors))
    return mapping


def convert_batch(rows, columns):
    for name, rule in columns.items():
        if name not in rows:
            if "required_from" not in rule or rows["source_month"].iat[0] >= rule["required_from"]:
                raise ValueError(f"Missing staging column: {name}")
            rows[name] = None
            continue
        values = rows[name]
        cast = rule["cast"]
        try:
            if cast == "integer":
                if pd.api.types.is_string_dtype(values.dtype) and not values.dropna().str.fullmatch(r"[+-]?[0-9]+").all():
                    raise ValueError("Expected whole numbers")
                rows[name] = values.astype("Int64")
            elif cast == "numeric" and not pd.api.types.is_numeric_dtype(values.dtype):
                rows[name] = pd.to_numeric(values, errors="raise")
            elif cast == "double" and values.dtype != "float64":
                rows[name] = values.astype("float64")
            elif cast == "timestamp" and not pd.api.types.is_datetime64_dtype(values.dtype):
                rows[name] = pd.to_datetime(values, errors="raise")
            elif cast == "string" and not pd.api.types.is_string_dtype(values.dtype):
                rows[name] = values.astype("string")
        except (ValueError, TypeError, OverflowError):
            first = rows["row_ordinal"].iat[0]
            raise ValueError(f"Invalid {cast} in {name}, batch starts at row {first}") from None
