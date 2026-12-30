import hashlib
import json
import shutil
from pathlib import Path

from utils.audit import event, fail, snapshot, transaction
from utils.files import register_inputs
from utils.months import month_start

if "data_loader" not in globals():
    from mage_ai.data_preparation.decorators import data_loader


def build_version():
    digest = hashlib.sha256()
    for folder in ("data_loaders", "transformers", "data_exporters", "utils", "config", "../dbt"):
        for path in sorted((Path("/lab/mage") / folder).rglob("*")):
            if path.suffix in {".py", ".sql", ".csv", ".yml"}:
                digest.update(path.name.encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()


def is_current(cursor, month, previous, files, policy, build):
    if not previous or (*files, policy, build) != previous[1:]:
        return False
    cursor.execute(
        """
        select count(*), min(file_id), max(file_id), min(row_ordinal), max(row_ordinal),
               sum(total_amount)
        from dds.fact_yellow_trip where source_month=%s
    """,
        (month,),
    )
    observed = cursor.fetchone()
    cursor.execute(
        """
        select f.expected_rows, (e.details->>'net')::numeric
        from audit.file_manifest f, audit.event_log e
        where f.file_id=%s and e.run_id=%s and e.event_type='verified'
    """,
        (files[0], previous[0]),
    )
    expected, net = cursor.fetchone()
    return observed == (expected, files[0], files[0], 1, expected, net)


def flag(value):
    if str(value).lower() not in ("true", "false"):
        raise ValueError("Expected true or false")
    return str(value).lower() == "true"


@data_loader
def start_run(**kwargs):
    month = str(kwargs.get("month", ""))
    date = month_start(month)
    sample = flag(kwargs.get("sample", True))
    replay = flag(kwargs.get("replay", False))
    build = build_version()
    with transaction() as cursor:
        policy = snapshot(cursor)
        cursor.execute(
            """
            insert into audit.etl_run(source_month, rule_snapshot, build_version)
            values (%s,%s,%s) returning run_id
        """,
            (date, json.dumps(policy), build),
        )
        job = cursor.fetchone()[0]
        event(cursor, job, "start_run", "start", "Running",
              request_id=kwargs.get("request_id"), month=month, sample=sample, replay=replay)

    try:
        with transaction() as cursor:
            if shutil.disk_usage("/runtime").free < 1024**3:
                raise RuntimeError("Less than 1 GiB free on runtime volume")
            cursor.execute(
                """
                select run_id, trip_file_id, lookup_file_id, shape_file_id, rule_snapshot, build_version
                from audit.current_month where source_month=%s
            """,
                (date,),
            )
            previous = cursor.fetchone()
            if previous:
                cursor.execute(
                    """
                    select (details->>'sample')::boolean from audit.event_log
                    where run_id=%s and event_type='registered'
                """,
                    (previous[0],),
                )
                was_sample = cursor.fetchone()[0]
                if replay:
                    sample = was_sample
                if sample and not was_sample:
                    raise ValueError("A sample cannot replace a full monthly load")
            if replay and not previous:
                raise ValueError("No previous release to replay")
            files = previous[1:4] if replay else register_inputs(cursor, month, sample)
            skip = is_current(cursor, date, previous, files, policy, build)
            cursor.execute(
                """
                update audit.etl_run set trip_file_id=%s, lookup_file_id=%s, shape_file_id=%s,
                    status=%s, ended_at=case when %s then now() end where run_id=%s
            """,
                (*files, "Skipped" if skip else "Running", skip, job),
            )
            event(
                cursor,
                job,
                "start_run",
                "registered",
                previous=previous[0] if previous else None,
                sample=sample,
                skip=skip,
                request_id=kwargs.get("request_id"),
            )
        return {"job": job, "month": month, "files": list(files), "skip": skip}
    except Exception as error:
        fail(job, "start_run", error)
        raise
