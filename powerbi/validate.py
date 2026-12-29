from pathlib import Path
import json
import urllib.request
from urllib.parse import urljoin, urldefrag
from jsonschema import Draft7Validator, RefResolver

base = Path(__file__).resolve().parent
folder = base / ".runtime" / "schemas"
folder.mkdir(parents=True, exist_ok=True)
schemas = {}


def fetch(url):
    if url in schemas:
        return schemas[url]
    if not url.startswith("https://developer.microsoft.com/json-schemas/"):
        raise ValueError(url)
    path = folder / url.split("json-schemas/")[1].replace("/", "_")
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(url, timeout=30).read())
    data = json.loads(path.read_bytes())
    schemas[url] = data

    def visit(x):
        if isinstance(x, dict):
            if "$ref" in x and not x["$ref"].startswith("#"):
                fetch(urldefrag(urljoin(url, x["$ref"])).url)
            for value in x.values():
                visit(value)
        elif isinstance(x, list):
            for value in x:
                visit(value)

    visit(data)
    return data


if __name__ == "__main__":
    paths = [
        base / "NYC.pbip",
        base / "NYC.SemanticModel/definition.pbism",
        base / "NYC.Report/definition.pbir",
        *sorted((base / "NYC.Report/definition").rglob("*.json")),
    ]
    for path in paths:
        data = json.loads(path.read_bytes())
        url = data["$schema"]
        schema = fetch(url)
        test = Draft7Validator(schema, resolver=RefResolver(url, schema, store=schemas))
        for error in test.iter_errors(data):
            print(path.name, list(error.absolute_path), error.message[:240])
            raise SystemExit(1)
    print(len(paths), "definitions pass")
