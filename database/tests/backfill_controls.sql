\set ON_ERROR_STOP on
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
WITH totals AS (
    SELECT source_month, min(file_id) AS first_file,max(file_id) AS last_file,
           count(*) AS rows,min(row_ordinal) AS first_row,max(row_ordinal) AS last_row,
           count(*) FILTER (WHERE total_amount IS NULL) AS missing_totals,
           sum(gross_trip_revenue) AS gross,sum(least(net_trip_revenue,0)) AS negatives,
           sum(net_trip_revenue) AS net,
           count(*) FILTER (WHERE passenger_count IS NULL) AS missing_passengers,
           count(*) FILTER (WHERE is_reversal_candidate) AS reversals
    FROM dds.v_yellow_trip GROUP BY source_month
), checks AS (
    SELECT run_id,count(*) AS rules,count(*) FILTER(WHERE outcome='Reject') AS errors
    FROM audit.rule_result GROUP BY run_id
), evidence AS (
    SELECT run_id, max(rows_affected) FILTER(WHERE event_type='copy') AS copied,
           max((details->>'net')::numeric) FILTER(WHERE event_type='quarantine') AS staged,
           max((details->>'net')::numeric) FILTER(WHERE event_type='tested') AS tested,
           max((details->>'net')::numeric) FILTER(WHERE event_type='verified') AS verified,
           max((details->>'tests')::int) AS tests,
           count(*) FILTER(WHERE event_type='publish') AS swaps,
           bool_or((details->>'sample')::boolean) AS sample
    FROM audit.event_log GROUP BY run_id
)
SELECT to_char(t.source_month,'YYYY-MM') AS month,r.run_id,m.expected_rows,t.rows,
       t.gross,t.negatives,t.net,t.missing_totals,t.missing_passengers,t.reversals,
       round(extract(epoch FROM r.ended_at-r.started_at),1) AS seconds,
       pg_total_relation_size(('dds.fact_yellow_trip_'||to_char(t.source_month,'YYYY_MM'))::regclass) AS child_bytes,
       a.rules,e.tests,
       coalesce(r.status='Success' AND t.first_file=r.trip_file_id AND t.last_file=r.trip_file_id
         AND t.first_row=1 AND t.last_row=t.rows AND t.rows=m.expected_rows AND t.rows=e.copied
         AND t.net=e.staged AND t.net=e.tested AND t.net=e.verified AND t.gross+t.negatives=t.net
         AND a.rules=10 AND a.errors=0
         AND e.tests=CASE WHEN r.package_name='yellow_taxi_etl' THEN 25 ELSE 24 END
         AND e.swaps=1 AND NOT e.sample
         AND NOT EXISTS (SELECT FROM audit.quarantine q WHERE q.run_id=r.run_id),false) AS reconciled
FROM totals t FULL JOIN audit.current_month r USING(source_month)
LEFT JOIN audit.file_manifest m ON m.file_id=r.trip_file_id
LEFT JOIN evidence e ON e.run_id=r.run_id
LEFT JOIN checks a ON a.run_id=r.run_id
ORDER BY t.source_month;
SELECT status,count(*) FROM audit.etl_run GROUP BY status;
SELECT count(*) AS rejected_positions FROM audit.quarantine;
SELECT min(started_at),max(ended_at),round(sum(extract(epoch FROM ended_at-started_at)),1) AS run_seconds
FROM audit.current_month;
SELECT pg_database_size(current_database()) AS database_bytes,
       pg_total_relation_size('staging.yellow_trip') AS trip_stage_bytes;
COMMIT;
