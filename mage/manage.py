import argparse
import csv
import json
from pathlib import Path

from utils.audit import event, snapshot, transaction
from data_exporters.publish_month import verify
from run import run_month, db_connection


def require_idle(cursor):
    cursor.execute("select 1 from audit.etl_run where status in ('Running', 'Published')")
    if cursor.fetchone():
        raise RuntimeError("Wait for the current load to finish")


def change_rule(code, parameters):
    with transaction() as cursor:
        cursor.execute("lock audit.dq_rule in share row exclusive mode")
        require_idle(cursor)
        rules = snapshot(cursor)
        if code not in rules or not rules[code]["parameters"]:
            raise ValueError("Choose speed, duration, dates or charges")
        if set(parameters) != set(rules[code]["parameters"]):
            raise ValueError("Supply all and only the registered parameters")
        if parameters == rules[code]["parameters"]:
            return
        cursor.execute(
            """
            update audit.dq_rule set rule_status='Decommissioned',updated_at=now()
            where rule_code=%s and rule_status='Active'
        """,
            (code,),
        )
        cursor.execute(
            """
            insert into audit.dq_rule(rule_code,version,rule_name,rule_type,rule_category,
                rule_action,risk_level,parameters)
            select rule_code,version+1,rule_name,rule_type,rule_category,rule_action,risk_level,%s
            from audit.dq_rule where rule_code=%s order by version desc limit 1
        """,
            (json.dumps(parameters), code),
        )
        active = snapshot(cursor)
        event(cursor, None, "configure", "rule_change", code=code, rule=active[code])


def rebuild():
    with transaction() as cursor:
        require_idle(cursor)
        rules = snapshot(cursor)
        cursor.execute(
            """
            select to_char(source_month,'YYYY-MM')
            from audit.current_month where rule_snapshot<>%s::jsonb order by source_month
        """,
            (json.dumps(rules),),
        )
        pending = cursor.fetchall()
        event(cursor, None, "rebuild", "hold_refresh", months=[row[0] for row in pending])
    for (month,) in pending:
        run_month(month, replay=True)
    with transaction() as cursor:
        require_idle(cursor)
        cursor.execute(
            """
            select count(*) from audit.current_month where rule_snapshot<>%s::jsonb or status<>'Success'
        """,
            (json.dumps(rules),),
        )
        if cursor.fetchone()[0] or snapshot(cursor) != rules:
            raise RuntimeError("Refresh remains on hold")
        event(cursor, None, "rebuild", "refresh_ready", count=len(pending))
    print("Refresh ready")


def recover(job):
    with transaction() as cursor:
        cursor.execute("set local lock_timeout = '10s'")
        cursor.execute("select status from audit.etl_run where run_id=%s for update", (job,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Unknown run ID")
        status = row[0]
        if status == "Running":
            cursor.execute(
                "select count(*) from audit.event_log where run_id=%s and event_type='publish'",
                (job,),
            )
            if cursor.fetchone()[0]:
                raise ValueError("Unexpected publication, inspect the ledger")
            cursor.execute(
                "update audit.etl_run set status='Failed',ended_at=now() where run_id=%s", (job,)
            )
            event(cursor, job, "recover", "abandoned", "Failed")
            print("Unpublished run closed. Retry the month.")
            return
    if status == "Published":
        print("Verified" if verify(job) else "Restored")
    else:
        print(status)


def export_errors(job):
    folder = Path("/runtime/exports")
    folder.mkdir(exist_ok=True)
    with transaction() as cursor, (folder / f"rejects-{job}.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["run_id", "file_id", "row_ordinal", "rule_codes"])
        cursor.execute(
            """
            select run_id,file_id,row_ordinal,rule_codes from audit.quarantine
            where run_id=%s order by file_id,row_ordinal
        """,
            (job,),
        )
        writer.writerows(cursor)
        event(cursor, job, "export", "csv_export", count=cursor.rowcount)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    rule = actions.add_parser("rule")
    rule.add_argument("code")
    rule.add_argument("parameters", type=json.loads)
    actions.add_parser("rebuild")
    for name in ("recover", "export"):
        actions.add_parser(name).add_argument("job", type=int)
    args = parser.parse_args()
    if args.action == "rule":
        change_rule(args.code, args.parameters)
    elif args.action == "rebuild":
        db_connection.start_session()
        rebuild()
    elif args.action == "recover":
        recover(args.job)
    else:
        export_errors(args.job)
