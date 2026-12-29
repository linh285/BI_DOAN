import subprocess

from utils.audit import tracked, assert_valid, check, event, transaction
from utils.dbt import dbt

if "transformer" not in globals():
    from mage_ai.data_preparation.decorators import transformer


@transformer
def test_candidate(ctx, **kwargs):
    if ctx["skip"]:
        return ctx

    with tracked(ctx["job"], "test_candidate"):
        job = ctx["job"]
        try:
            tests = dbt(ctx, "test")
        except (subprocess.CalledProcessError, ValueError):
            with transaction() as cursor:
                check(cursor, job, "balance", 1, 1)
            raise
        with transaction() as cursor:
            cursor.execute(
                """
                select count(*),sum(total_amount),count(*) filter(where not is_valid_duration),
                    count(*) filter(where not is_valid_speed),count(*) filter(where is_historical_date_outlier),
                    count(*) filter(where rate_sk=-1 or pickup_zone_sk=-1 or dropoff_zone_sk=-1),
                    count(*) filter(where not is_complete_monetary or abs(total_amount -
                       (fare_amount+extra+mta_tax+tip_amount+tolls_amount+improvement_surcharge+
                        congestion_surcharge+airport_fee+coalesce(cbd_congestion_fee,0))) >
                        (r.rule_snapshot #>> '{charges,parameters,usd}')::numeric),
                    'work.candidate'::regclass::oid
                from work.candidate cross join audit.etl_run r where r.run_id=%s
            """,
                (job,),
            )
            count, net, duration, speed, dates, unknown, charges, oid = cursor.fetchone()
            for code, hits in (
                ("duration", duration),
                ("speed", speed),
                ("dates", dates),
                ("unknown", unknown),
                ("charges", charges),
                ("balance", 0),
            ):
                check(cursor, job, code, count, hits)
            event(
                cursor, job, "test_candidate", "tested", count=count, net=net, oid=oid, tests=tests
            )
        assert_valid(job)
    return ctx
