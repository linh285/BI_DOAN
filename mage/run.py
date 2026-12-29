import argparse
import re
from uuid import uuid4

from mage_ai.orchestration.db import db_connection
from mage_ai.orchestration.triggers.api import trigger_pipeline

from utils.audit import transaction


def run_month(month, sample=False, replay=False):
    if not re.fullmatch(r"202[345]-(0[1-9]|1[0-2])", month):
        raise ValueError("Expected YYYY-MM in 2023-2025")

    request_id = uuid4().hex
    run = trigger_pipeline(
        pipeline_uuid="yellow_taxi_etl",
        variables={"month": month, "sample": sample, "replay": replay, "request_id": request_id},
        check_status=True,
        error_on_failure=True,
        poll_interval=3,
        poll_timeout=7200,
        verbose=False,
    )
    with transaction() as cursor:
        cursor.execute(
            """
            select run_id, r.status
            from audit.etl_run r join audit.event_log e using(run_id)
            where e.event_type='registered' and e.details->>'request_id'=%s
        """,
            (request_id,),
        )
        release = cursor.fetchone()
    if not release or release[1] not in ("Success", "Skipped"):
        raise RuntimeError(f"Unverified release for {month}, Mage run {run.id}")
    print(month, *release, "Mage run", run.id, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--sample", action="store_true")
    mode.add_argument("--full", action="store_true")
    parser.add_argument("months", nargs="+")
    args = parser.parse_args()
    db_connection.start_session()
    for month in args.months:
        run_month(month, sample=args.sample)
