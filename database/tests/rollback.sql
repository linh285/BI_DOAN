\set ON_ERROR_STOP on
BEGIN;
SET LOCAL lock_timeout='5s';

DO $$
DECLARE
    original audit.etl_run;
    job bigint;
    old_oid oid;
    n bigint;
    candidate_oid oid;
    month_name text;
    failures bigint;
BEGIN
    SELECT * INTO STRICT original FROM audit.current_month
    WHERE trip_file_id=(SELECT file_id FROM staging.yellow_trip LIMIT 1)
    AND status='Success';
    IF EXISTS (
        SELECT FROM audit.current_month r
        LEFT JOIN audit.event_log e ON e.run_id=r.run_id AND e.event_type='registered'
        WHERE e.details->>'sample' IS DISTINCT FROM 'true'
    ) THEN RAISE EXCEPTION 'Sample database required'; END IF;
    month_name := 'dds.fact_yellow_trip_' || to_char(original.source_month,'YYYY_MM');
    old_oid := month_name::regclass::oid;
    SELECT count(*) INTO n FROM staging.yellow_trip;
    IF n>100000 OR n<2 THEN RAISE EXCEPTION 'Run against a small sample only'; END IF;
    INSERT INTO audit.etl_run(source_month,trip_file_id,lookup_file_id,shape_file_id,rule_snapshot,build_version)
      VALUES(original.source_month,original.trip_file_id,original.lookup_file_id,original.shape_file_id,
             original.rule_snapshot,'rollback-test') RETURNING run_id INTO job;
    INSERT INTO audit.event_log(run_id,flow_name,event_type,status,details)
      VALUES(job,'test','registered','Success',jsonb_build_object('previous',original.run_id));

    BEGIN
        INSERT INTO audit.etl_run(source_month,rule_snapshot,build_version)
        VALUES(original.source_month,original.rule_snapshot,'concurrent-test');
        RAISE EXCEPTION 'Concurrent run accepted';
    EXCEPTION WHEN unique_violation THEN
        RAISE NOTICE 'PASS: concurrent writer blocked';
    END;

    BEGIN
        UPDATE staging.yellow_trip SET passenger_count=1.5,rate_code=900 WHERE row_ordinal=1;
        failures := audit.validate_input(job);
        IF failures<>1 OR NOT EXISTS (
            SELECT FROM audit.quarantine WHERE run_id=job AND row_ordinal=1
              AND rule_codes @> ARRAY['numeric','codes']
        ) THEN RAISE EXCEPTION 'Invalid rejection count'; END IF;
        BEGIN
            PERFORM audit.swap_month(job);
            RAISE EXCEPTION 'Unexpected publication';
        EXCEPTION WHEN raise_exception THEN
            IF SQLERRM<>'Stale or incomplete candidate' THEN RAISE; END IF;
        END;
        RAISE SQLSTATE 'P9001';
    EXCEPTION WHEN SQLSTATE 'P9001' THEN
        RAISE NOTICE 'PASS: two reasons, one rejection, publication blocked';
    END;

    ALTER TABLE IF EXISTS work.candidate RENAME TO saved_candidate;
    CREATE TABLE work.rollback_fixture (LIKE dds.fact_yellow_trip INCLUDING ALL);
    ALTER TABLE work.rollback_fixture RENAME TO candidate;
    INSERT INTO work.candidate (source_month,file_id,row_ordinal,pickup_zone_sk,dropoff_zone_sk,
        vendor_sk,rate_sk,payment_sk,is_reversal_candidate,is_valid_duration,is_valid_speed,is_historical_date_outlier)
    VALUES(original.source_month,original.trip_file_id,1,-1,-1,-1,-1,-1,false,false,false,false);
    candidate_oid := 'work.candidate'::regclass::oid;
    INSERT INTO audit.event_log(run_id,flow_name,event_type,status,details)
      VALUES(job,'test','tested','Success',jsonb_build_object('oid',candidate_oid));
    INSERT INTO audit.rule_result(run_id,rule_code,version,eligible_rows,violation_count,outcome)
      SELECT job,rule_code,version,eligible_rows,violation_count,outcome FROM audit.rule_result WHERE run_id=original.run_id;

    BEGIN
        UPDATE audit.rule_result SET outcome='Reject', violation_count=1
        WHERE run_id=job AND rule_code='balance';
        PERFORM audit.swap_month(job);
        RAISE EXCEPTION 'Published despite failed balance test';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM<>'Stale or incomplete candidate' THEN RAISE; END IF;
        RAISE NOTICE 'PASS: failed balance gate blocked publication';
    END;

    BEGIN
        UPDATE audit.event_log SET details='{"oid":0}' WHERE run_id=job AND event_type='tested';
        PERFORM audit.swap_month(job);
        RAISE EXCEPTION 'Published untested candidate';
    EXCEPTION WHEN raise_exception THEN
        IF SQLERRM<>'Candidate changed' THEN RAISE; END IF;
        RAISE NOTICE 'PASS: mismatched candidate identity blocked';
    END;

    BEGIN
        UPDATE work.candidate SET source_month='2018-05-01';
        PERFORM audit.swap_month(job);
        RAISE EXCEPTION 'Expected attachment failure';
    EXCEPTION WHEN check_violation THEN
        IF month_name::regclass::oid<>old_oid THEN RAISE EXCEPTION 'Lost original partition'; END IF;
        RAISE NOTICE 'PASS: failed attachment restored original partition';
    END;
    PERFORM audit.swap_month(job);
    IF month_name::regclass::oid<>candidate_oid THEN RAISE EXCEPTION 'Expected new child'; END IF;
    PERFORM audit.swap_month(job,true);
    IF month_name::regclass::oid<>old_oid OR
        (SELECT count(*) FROM dds.fact_yellow_trip WHERE source_month=original.source_month)<>n
        THEN RAISE EXCEPTION 'Restore failed'; END IF;
    RAISE NOTICE 'PASS: reverse swap restored original rows and identity';
END $$;

ROLLBACK;
