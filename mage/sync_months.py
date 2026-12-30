import argparse
from datetime import datetime, timedelta
import os
from urllib.error import HTTPError
from zoneinfo import ZoneInfo

from utils.audit import event, transaction
from utils.files import trip_file
from utils.months import missing_months, month_start


def pending_months(start, through):
    with transaction() as cursor:
        cursor.execute("select run_id from audit.etl_run where status in ('Running','Published')")
        if cursor.fetchone():
            raise RuntimeError("Wait for ETL to finish or recover the interrupted run first")
        cursor.execute("""
            select to_char(c.source_month, 'YYYY-MM'),
                   (e.details->>'sample')::boolean
            from audit.current_month c
            left join audit.event_log e on e.run_id=c.run_id and e.event_type='registered'
            where c.status='Success'
        """)
        published = dict(cursor.fetchall())
    if any(sample is not False for sample in published.values()):
        raise RuntimeError("Automatic loading requires a separate full warehouse")
    return missing_months(start, through, published)


def sync_months(start, through=None, plan=False):
    today = datetime.now(ZoneInfo("America/New_York")).date()
    last_closed = (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    through = through or last_closed
    if month_start(through) > month_start(last_closed):
        raise ValueError("Only completed calendar months can be synchronized")
    pending = pending_months(start, through)
    print("Missing months:", pending, flush=True)
    if plan or not pending:
        return pending

    from run import run_month

    for month in pending:
        try:
            trip_file(month)
        except (FileNotFoundError, HTTPError) as error:
            if isinstance(error, HTTPError) and error.code != 403:
                raise
            if isinstance(error, FileNotFoundError) and not isinstance(error.__cause__, HTTPError):
                raise
            code = getattr(error, "code", 404)
            print(month, "TLC HTTP", code, "pending for next check", flush=True)
            with transaction() as cursor:
                event(cursor, None, "yellow_taxi_sync", "source_unavailable",
                      "Pending", month=month, http_status=code)
            continue
        run_month(month)
    return pending


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=os.getenv("TLC_START_MONTH"))
    parser.add_argument("--through")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    if not args.start:
        parser.error("Supply --start YYYY-MM or set TLC_START_MONTH")
    if not args.plan:
        from mage_ai.orchestration.db import db_connection
        db_connection.start_session()
    sync_months(args.start, args.through, args.plan)
