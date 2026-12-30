\set ON_ERROR_STOP on
BEGIN READ ONLY;
DO $$
DECLARE
    missing_months text;
BEGIN
    WITH expected AS (
        SELECT month_start::date AS source_month
        FROM generate_series(timestamp '2023-01-01', timestamp '2025-12-01', interval '1 month') AS month_start
    ), verified AS (
        SELECT r.source_month
        FROM audit.current_month r
        JOIN audit.file_manifest f ON f.file_id = r.trip_file_id AND f.source_month = r.source_month
            AND f.source_kind = 'yellow_trip'
        JOIN audit.event_log source ON source.run_id = r.run_id AND source.event_type = 'registered'
        JOIN audit.event_log final ON final.run_id = r.run_id AND final.event_type = 'verified'
        JOIN pg_inherits p ON p.inhparent = 'dds.fact_yellow_trip'::regclass
            AND p.inhrelid = to_regclass('dds.fact_yellow_trip_' || to_char(r.source_month, 'YYYY_MM'))
        WHERE r.status = 'Success'
          AND NOT EXISTS (SELECT FROM audit.etl_run WHERE status IN ('Running','Published'))
          AND r.rule_snapshot = (
              SELECT jsonb_object_agg(rule_code,to_jsonb(d)-'updated_at'-'rule_name')
              FROM audit.dq_rule d WHERE rule_status='Active'
          ) AND source.details->>'sample' = 'false'
          AND final.rows_affected = f.expected_rows
    )
    SELECT string_agg(to_char(e.source_month, 'YYYY-MM'), ', ' ORDER BY e.source_month)
    INTO missing_months
    FROM expected e LEFT JOIN verified v USING (source_month)
    WHERE v.source_month IS NULL;

    IF missing_months IS NOT NULL THEN
        RAISE EXCEPTION 'Missing, sampled or unverified months: %', missing_months;
    END IF;
    RAISE NOTICE 'PASS: all 36 required months verified (2023-01 through 2025-12). Extra months are outside the report.';
END $$;
COMMIT;
