\set ON_ERROR_STOP on
DO $$
BEGIN
    IF current_setting('server_version_num')::int NOT BETWEEN 160000 AND 169999 THEN
        RAISE EXCEPTION 'PostgreSQL 16 required';
    END IF;
    IF EXISTS (SELECT FROM audit.etl_run WHERE status IN ('Running','Published')) THEN
        RAISE EXCEPTION 'Wait for the current load or recover it before verification';
    END IF;
    IF (SELECT count(*) FROM audit.current_month WHERE status='Success')<3 THEN
        RAISE EXCEPTION 'Expected three verified months';
    END IF;
    IF EXISTS (
        SELECT FROM audit.current_month r
        JOIN audit.file_manifest m ON m.file_id=r.trip_file_id
        LEFT JOIN dds.fact_yellow_trip f ON f.source_month=r.source_month
        GROUP BY r.run_id,r.trip_file_id,m.expected_rows
        HAVING min(f.file_id)<>r.trip_file_id OR max(f.file_id)<>r.trip_file_id
        OR count(f.file_id)<>m.expected_rows OR min(f.row_ordinal)<>1 OR max(f.row_ordinal)<>m.expected_rows
        OR sum(f.total_amount) IS DISTINCT FROM (
            SELECT (details->>'net')::numeric FROM audit.event_log
            WHERE run_id=r.run_id AND event_type='verified'
        )
    ) THEN RAISE EXCEPTION 'Incomplete release'; END IF;
    IF EXISTS (
        SELECT FROM audit.current_month r
        WHERE r.status<>'Success'
            OR (SELECT count(*) FROM audit.rule_result q WHERE q.run_id=r.run_id AND outcome<>'Reject')<>10
            OR EXISTS (SELECT FROM audit.quarantine q WHERE q.run_id=r.run_id)
            OR NOT EXISTS (
                SELECT FROM audit.event_log e WHERE e.run_id=r.run_id AND e.event_type='tested'
                AND (e.details->>'tests')::int=CASE WHEN r.package_name='yellow_taxi_etl' THEN 25 ELSE 24 END
            )
    ) THEN RAISE EXCEPTION 'Missing tests or rejected release'; END IF;
    IF (SELECT count(boundary_geojson) FROM dds.dim_zone)<>263
        OR EXISTS (SELECT FROM dds.dim_zone WHERE location_id IN (264,265) AND boundary_geojson IS NOT NULL)
        THEN RAISE EXCEPTION 'Invalid zones'; END IF;
    IF has_table_privilege('bi_reader','audit.quarantine','SELECT')
       OR has_table_privilege('bi_reader','dds.fact_yellow_trip','INSERT')
       OR NOT has_table_privilege('bi_reader','dds.v_yellow_trip','SELECT')
       THEN RAISE EXCEPTION 'Unexpected BI privileges'; END IF;
    RAISE NOTICE 'PASS: PostgreSQL 16, month coverage, zones and BI access';
END $$;
