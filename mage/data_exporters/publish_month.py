import subprocess

from utils.audit import tracked, event, transaction
from utils.dbt import dbt

if "data_exporter" not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


def verify(job):
    with transaction() as cursor:
        cursor.execute("set local lock_timeout = '10s'")
        cursor.execute(
            """
            select r.source_month,r.trip_file_id,e.rows_affected,e.details->>'net',e.details->>'oid'
            from audit.etl_run r join audit.event_log e using(run_id)
            where run_id=%s and r.status='Published' and e.event_type='tested' for update of r
        """,
            (job,),
        )
        row = cursor.fetchone()
        if not row:
            raise ValueError("No committed release pending verification")
        month, file_id, expected, net, oid = row
        cursor.execute(
            """
            select count(*),min(file_id),max(file_id),sum(net_trip_revenue)::text
            from dds.v_yellow_trip where source_month=%s
        """,
            (month,),
        )
        count, first, last, total = cursor.fetchone()
        cursor.execute(
            "select to_regclass(%s)::oid", ("dds.fact_yellow_trip_" + month.strftime("%Y_%m"),)
        )
        same_table = str(cursor.fetchone()[0]) == oid
        if not same_table or (count, first, last, total) != (expected, file_id, file_id, net):
            cursor.execute("select audit.swap_month(%s,true)", (job,))
            return False
        cursor.execute(
            "update audit.etl_run set status='Success',ended_at=now() where run_id=%s", (job,)
        )
        cursor.execute(f"drop table if exists work.previous_{int(job)}")
        event(cursor, job, "publish_month", "verified", count=count, net=total)
        return True


@data_exporter
def publish_month(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "publish_month"):
        job = ctx["job"]
        try:
            dbt(ctx, "run-operation publish_month")
        except subprocess.CalledProcessError:
            with transaction() as cursor:
                cursor.execute("set local lock_timeout = '10s'")
                cursor.execute(
                    "select status from audit.etl_run where run_id=%s for update", (job,)
                )
                if cursor.fetchone()[0] != "Published":
                    raise
        if not verify(job):
            raise ValueError("Live checks failed, previous partition restored")
    return ctx
