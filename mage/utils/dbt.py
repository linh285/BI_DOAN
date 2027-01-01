import json
import os
import subprocess
from pathlib import Path

PROJECT = Path("/lab/dbt")
REQUIRED_SQL_TESTS = {
    "test.yellow.reference_integrity",
    "test.yellow.source_balance",
    "test.yellow.trip_contract",
    "test.yellow.zone_coverage",
}
MIN_COLUMN_TESTS = 21


def validate_tests(nodes, results):
    expected = {key for key in nodes if key.startswith("test.")}
    missing = REQUIRED_SQL_TESTS - expected
    if missing:
        raise ValueError(f"Missing required dbt tests: {', '.join(sorted(missing))}")
    column_count = sum(1 for key in expected if nodes[key].get("column_name"))
    if column_count < MIN_COLUMN_TESTS:
        raise ValueError(f"Expected at least {MIN_COLUMN_TESTS} column tests, found {column_count}")

    executed = {result["unique_id"] for result in results}
    if expected != executed or len(results) != len(expected):
        raise ValueError("dbt results do not match the test manifest")
    if any(result["status"] != "pass" for result in results):
        raise ValueError("Required dbt test did not pass")
    return len(results)


def dbt(context, command):
    args = [
        "dbt",
        *command.split(),
        "--profiles-dir",
        str(PROJECT),
        "--vars",
        json.dumps(
            {"run_id": context["job"], "month": context["month"], "file_id": context["files"][0]}
        ),
    ]
    env = dict(
        os.environ,
        DBT_TARGET_PATH="/runtime/target",
        DBT_LOG_PATH="/runtime/dbt_logs",
        DBT_USE_COLORS="false",
        DBT_PARTIAL_PARSE="false",
    )
    subprocess.run(args, cwd=PROJECT, env=env, check=True)
    if command == "test":
        results = json.loads(Path("/runtime/target/run_results.json").read_text())["results"]
        manifest = json.loads(Path("/runtime/target/manifest.json").read_text())
        return validate_tests(manifest["nodes"], results)
