import json
from contextlib import contextmanager
from datetime import date

import psycopg2


@contextmanager
def transaction():
    connection = psycopg2.connect("")
    try:
        with connection, connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()


def event(cursor, job, flow, kind, status="Success", count=None, **details):
    cursor.execute(
        """
        insert into audit.event_log(run_id,flow_name,event_type,status,rows_affected,details)
        values (%s,%s,%s,%s,%s,%s)
    """,
        (job, flow, kind, status, count, json.dumps(details, default=str)),
    )


def snapshot(cursor):
    cursor.execute(
        """
        select jsonb_object_agg(rule_code,to_jsonb(d)-'updated_at'-'rule_name') from audit.dq_rule d
        where rule_status='Active'
    """
    )
    rules = cursor.fetchone()[0]
    required = {
        "alias",
        "numeric",
        "references",
        "codes",
        "duration",
        "speed",
        "dates",
        "unknown",
        "charges",
        "balance",
    }
    if not rules or set(rules) != required:
        raise ValueError("Expected all ten registered checks")
    for key in ("numeric", "references", "codes", "balance"):
        if rules[key]["rule_action"] != "Reject":
            raise ValueError("Mandatory quality gate disabled")
    for key, unit in (("speed", "mph"), ("duration", "seconds"), ("charges", "usd")):
        value = rules[key]["parameters"][unit]
        if type(value) not in (int, float) or not 0 < value < 100000000:
            raise ValueError(f"Invalid limit for {unit}")
    window = rules["dates"]["parameters"]
    if date.fromisoformat(window["start"]) >= date.fromisoformat(window["end"]):
        raise ValueError("Invalid date range")
    return rules


def check(cursor, job, code, total, hits):
    cursor.execute("select audit.record_check(%s,%s,%s,%s)", (job, code, total, hits))


def assert_valid(job):
    with transaction() as cursor:
        cursor.execute(
            """
            select rule_code from audit.rule_result where run_id=%s and outcome='Reject'
        """,
            (job,),
        )
        failures = [row[0] for row in cursor]
        if failures:
            raise ValueError(f"Rejected by {failures}")


def fail(job, flow, error):
    with transaction() as cursor:
        cursor.execute(
            """
            update audit.etl_run set status='Failed',ended_at=now()
            where run_id=%s and status='Running'
        """,
            (job,),
        )
        event(
            cursor,
            job,
            flow,
            "error",
            "Failed",
            error=type(error).__name__,
            sqlstate=getattr(error, "pgcode", None),
        )


@contextmanager
def tracked(job, block):
    with transaction() as cursor:
        cursor.execute("select status from audit.etl_run where run_id=%s", (job,))
        if cursor.fetchone() != ("Running",):
            raise ValueError("Inactive run")
        event(cursor, job, block, "start", "Running")
    try:
        yield
    except Exception as error:
        fail(job, block, error)
        raise
    with transaction() as cursor:
        event(cursor, job, block, "finish")
