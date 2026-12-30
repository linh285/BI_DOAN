from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parent
output = base / ".runtime"
output.mkdir(exist_ok=True)
compose = ["docker", "compose", "-f", "docker-compose.yml"]
subprocess.run(
    compose + [
        "exec", "-T", "db", "psql", "-X", "-U", "etl_runner", "-d", "yellow",
        "-f", "/database/tests/full_months.sql",
    ],
    cwd=base.parent,
    check=True,
)
pg = compose + [
    "exec",
    "-T",
    "db",
    "psql",
    "-X",
    "-q",
    "-U",
    "bi_reader",
    "-d",
    "yellow",
    "-v",
    "ON_ERROR_STOP=1",
]
queries = sorted((base / "sql").glob("*.sql"))
if sys.argv[1:]:
    queries = [q for q in queries if q.stem in sys.argv[1:]]
    if len(queries) != len(set(sys.argv[1:])):
        raise ValueError("Unknown extract")

with TemporaryDirectory(dir=output) as pending:
    for query in queries:
        sql = query.read_text(encoding="utf-8").strip().rstrip(";")
        body = f"begin read only; set work_mem='32MB'; copy ({sql}) to stdout with csv header; commit;"
        print(query.stem, flush=True)
        target = Path(pending) / f"{query.stem}.csv"
        with target.open("wb") as stream:
            subprocess.run(pg, input=body.encode(), stdout=stream, cwd=base.parent, check=True)
    for target in Path(pending).glob("*.csv"):
        target.replace(output / target.name)
