import csv
import json
from zipfile import ZIP_DEFLATED, ZipFile

from check_release import contents
from model import cache, root


def prepare_table(table, folder):
    columns = [column["name"] for column in table["columns"]]
    path = folder / (table["name"] + ".csv")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(contents(table))
    query = table["partitions"][0]["source"]
    types = next(line for line in query["expression"] if "Table.TransformColumnTypes" in line)
    query["expression"] = [
        "let",
        f'    Source = Csv.Document(File.Contents("{path}"), [Delimiter=",", Columns={len(columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Data = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        types,
        "in",
        "    Typed",
    ]
    print(table["name"], path.stat().st_size, flush=True)


def prepare():
    folder = cache / "import"
    folder.mkdir(parents=True, exist_ok=True)
    target = cache / "NYC_Desktop.pbit"
    with ZipFile(root / "NYC.pbit") as template:
        model = json.loads(template.read("DataModelSchema").decode("utf-16le"))
        for table in model["model"]["tables"]:
            if table["name"] in {"Companies", "Flow", "Routes"}:
                prepare_table(table, folder)
        with ZipFile(target, "w", compression=ZIP_DEFLATED) as desktop:
            for name in template.namelist():
                if name == "DataModelSchema":
                    data = json.dumps(model, ensure_ascii=False, separators=(",", ":")).encode("utf-16le")
                else:
                    data = template.read(name)
                desktop.writestr(name, data)
    print(target)


if __name__ == "__main__":
    prepare()
