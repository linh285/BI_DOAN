import json
import os
import subprocess
from pathlib import Path

PROJECT = Path("/lab/dbt")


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
        expected = {key for key in manifest["nodes"] if key.startswith("test.")}
        executed = {result["unique_id"] for result in results}
        if (
            not expected
            or expected != executed
            or any(result["status"] != "pass" for result in results)
        ):
            raise ValueError("Required dbt test did not pass")
        return len(results)
