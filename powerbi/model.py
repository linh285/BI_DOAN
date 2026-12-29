from pathlib import Path
from itertools import islice
from base64 import b64encode
import csv
import json
import zlib
from uuid import uuid5, NAMESPACE_URL

root = Path(__file__).resolve().parent
cache = root / ".runtime"
report = root / "NYC.Report"
definitions = report / "definition"
pbism = root / "NYC.SemanticModel"
prefix = "https://developer.microsoft.com/json-schemas/fabric/"
item = prefix + "item/"
schema = item + "report/definition/"
periods = [f"{year}-{month:02d}" for year in range(2023, 2026) for month in range(1, 13)]
tables = []
relationships = []
csv.field_size_limit(8000000)
account = "#,0.00;-#,0.00;0.00"
integer = "#,0"
pcent = "0.00%;-0.00%;0.00%"


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def records(name):
    with (cache / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def table(name, fields, rows, measures, sorts=None):
    sorts = sorts or {}
    types = {
        "s": ("string", "type text"),
        "i": ("int64", "Int64.Type"),
        "d": ("double", "type number"),
        "m": ("decimal", "Currency.Type"),
    }
    cols = []
    transforms = []
    for label, kind in fields.items():
        cols.append(dict(name=label, dataType=types[kind][0], sourceColumn=label, summarizeBy="none"))
        if label in sorts:
            cols[-1]["sortByColumn"] = sorts[label]
        transforms.append('{"' + label + '", ' + types[kind][1] + "}")
    chunks = []
    row_count = 0
    iterator = iter(rows)
    while True:
        values = [
            [str(x) if x is not None and x != "" else None for x in line]
            for line in islice(iterator, 4000)
        ]
        if not values:
            break
        row_count += len(values)
        assert all(len(line) == len(fields) for line in values)
        raw = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode()
        data = b64encode(zlib.compress(raw, 9)[2:-4]).decode()
        chunks.append(
            'Json.Document(Binary.Decompress(Binary.FromText("'
            + data
            + '", BinaryEncoding.Base64), Compression.Deflate))'
        )
    source = [
        "let",
        "    Rows = List.Combine({",
        ",\n".join("        " + c for c in chunks),
        "    }),",
        "    Data = Table.FromRows(Rows, "
        + json.dumps(list(fields), ensure_ascii=False).replace("[", "{").replace("]", "}")
        + "),",
        "    Typed = Table.TransformColumnTypes(Data, {" + ", ".join(transforms) + '}, "en-US")',
        "in",
        "    Typed",
    ]
    measures = [
        dict(
            name=key,
            expression=expr,
            **({"dataCategory": "ImageUrl"} if fmt == "image" else {"formatString": fmt}),
        )
        for key, (expr, fmt) in measures.items()
    ]
    tables.append(
        dict(
            name=name,
            columns=cols,
            measures=measures,
            partitions=[dict(name=name, mode="import", source=dict(type="m", expression=source))],
        )
    )
    print(name, row_count)


def link(fact, fk, dimension, pk):
    key = str(uuid5(NAMESPACE_URL, f"nyc/{fact}/{fk}/{dimension}/{pk}"))
    relationships.append(dict(name=key, fromTable=fact, fromColumn=fk, toTable=dimension, toColumn=pk))


def finish():
    write(
        root / "NYC.pbip",
        {
            "$schema": prefix + "pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "NYC.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )

    emit_model()
    write(
        report / "definition.pbir",
        {
            "$schema": item + "report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../NYC.SemanticModel"}},
        },
    )
    write(
        definitions / "version.json",
        {"$schema": schema + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
    )


def calendar():
    rows = []
    for r in records("Calendar"):
        d = r["day"]
        if d[:7] in periods:
            rows.append(
                [
                    d[:4],
                    d[:7],
                    d[5:7],
                    d[8:],
                    d,
                    *[
                        r[k]
                        for k in "trips passengers known net gross fare tip other miles moving".split()
                    ],
                ]
            )
    table(
        "CalendarTrips",
        dict(
            Year="s",
            Month="s",
            MonthNo="s",
            Day="s",
            DateKey="s",
            N="i",
            Pax="i",
            Known="i",
            Amount="m",
            Positive="m",
            Fare="m",
            Tip="m",
            Other="m",
            Miles="d",
            Moving="i",
        ),
        rows,
        {
            "Số chuyến": ("SUM('CalendarTrips'[N])", integer),
            "Hành khách": ("SUM('CalendarTrips'[Pax])", integer),
            "Biết số khách": ("DIVIDE(SUM('CalendarTrips'[Known]), [Số chuyến])", pcent),
            "Doanh thu": ("SUM('CalendarTrips'[Amount])", account),
            "USD mỗi chuyến": ("DIVIDE([Doanh thu],[Số chuyến])", account),
            "Tiền dương": ("SUM('CalendarTrips'[Positive])", account),
            "Điều chỉnh âm": ("[Doanh thu]-[Tiền dương]", account),
            "Chuyến mỗi ngày": ("DIVIDE([Số chuyến],COUNTROWS('CalendarTrips'))", integer),
            "Khách mỗi ngày": ("DIVIDE([Hành khách],COUNTROWS('CalendarTrips'))", integer),
            "Thu mỗi ngày": ("DIVIDE([Doanh thu],COUNTROWS('CalendarTrips'))", account),
            "Cước mỗi chuyến": ("DIVIDE(SUM('CalendarTrips'[Fare]), [Số chuyến])", account),
            "Boa mỗi chuyến": ("DIVIDE(SUM('CalendarTrips'[Tip]), [Số chuyến])", account),
        },
    )


def emit_model():
    folder = pbism / "definition"
    write(
        pbism / "definition.pbism",
        {
            "$schema": item + "semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.0",
            "settings": {},
        },
    )
    folder.mkdir(exist_ok=True)
    (folder / "tables").mkdir(exist_ok=True)
    (folder / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1601\n", encoding="utf-8")
    lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
    ]
    for tab in tables:
        name = tab["name"]
        lines.append("ref table '" + name + "'")
        props = ["table '" + name + "'", ""]
        for m in tab["measures"]:
            props += ["\tmeasure '" + m["name"] + "' = " + m["expression"]]
            for option in ("formatString", "dataCategory"):
                if option in m:
                    props.append("\t\t" + option + ": " + m[option])
            props.append("")
        for c in tab["columns"]:
            props += [
                "\tcolumn '" + c["name"] + "'",
                "\t\tdataType: " + c["dataType"],
                "\t\tsummarizeBy: none",
                "\t\tsourceColumn: " + c["sourceColumn"],
            ]
            if "sortByColumn" in c:
                props += ["\t\tsortByColumn: '" + c["sortByColumn"] + "'"]
            props.append("")
        parts = tab["partitions"][0]["source"]["expression"]
        props += ["\tpartition '" + name + "' = m", "\t\tmode: import", "\t\tsource ="]
        props += ["\t\t\t\t" + row for row in "\n".join(parts).splitlines()]
        (folder / "tables" / (name + ".tmdl")).write_text("\n".join(props) + "\n", encoding="utf-8")
    (folder / "model.tmdl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    lines = []
    for rel in relationships:
        lines.extend(
            [
                "relationship " + rel["name"],
                "\tfromColumn: '" + rel["fromTable"] + "'.'" + rel["fromColumn"] + "'",
                "\ttoColumn: '" + rel["toTable"] + "'.'" + rel["toColumn"] + "'",
                "",
            ]
        )
    (folder / "relationships.tmdl").write_text("\n".join(lines), encoding="utf-8")