CREATE OR REPLACE FUNCTION audit.swap_month(job bigint, undo boolean DEFAULT false)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    r audit.etl_run;
    child text;
    prior text;
    next_month date;
    predecessor bigint;
    head bigint;
    controls jsonb;
    has_previous boolean;
BEGIN
    SET LOCAL lock_timeout = '10s';
    SELECT * INTO STRICT r FROM audit.etl_run WHERE run_id=job FOR UPDATE;
    PERFORM pg_advisory_xact_lock(73, to_char(r.source_month,'YYYYMM')::int);
    LOCK TABLE ONLY dds.fact_yellow_trip IN ACCESS EXCLUSIVE MODE;
    LOCK TABLE dds.dim_zone IN SHARE ROW EXCLUSIVE MODE;
    child := 'fact_yellow_trip_' || to_char(r.source_month,'YYYY_MM');
    prior := 'previous_' || job;
    next_month := (r.source_month + interval '1 month')::date;
    SELECT run_id INTO head FROM audit.current_month WHERE source_month=r.source_month;
    SELECT (details->>'previous')::bigint INTO STRICT predecessor
      FROM audit.event_log WHERE run_id=job AND event_type='registered';
    has_previous := CASE WHEN undo THEN to_regclass('work.' || prior) IS NOT NULL
                         ELSE to_regclass('dds.' || child) IS NOT NULL END;
    IF predecessor IS NOT NULL AND NOT has_previous THEN
        RAISE EXCEPTION 'Previous partition missing for %', r.source_month;
    END IF;
    IF undo THEN
        IF r.status<>'Published' OR head IS DISTINCT FROM job THEN
            RAISE EXCEPTION 'Cannot restore this release';
        END IF;
        EXECUTE format('ALTER TABLE dds.fact_yellow_trip DETACH PARTITION dds.%I',child);
        EXECUTE format('DROP TABLE dds.%I',child);
        IF has_previous THEN
            EXECUTE format('ALTER TABLE work.%I RENAME TO %I',prior,child);
            EXECUTE format('ALTER TABLE work.%I SET SCHEMA dds',child);
        END IF;
        DELETE FROM dds.dim_zone z WHERE NOT EXISTS
            (SELECT FROM work.previous_zones p WHERE p.zone_sk=z.zone_sk);
        INSERT INTO dds.dim_zone SELECT * FROM work.previous_zones
        ON CONFLICT (zone_sk) DO UPDATE SET
            zone_name=excluded.zone_name, borough=excluded.borough,service_zone=excluded.service_zone,
            lookup_file_id=excluded.lookup_file_id,lookup_ordinal=excluded.lookup_ordinal,
            shape_file_id=excluded.shape_file_id,shape_ordinal=excluded.shape_ordinal,
            boundary_geojson=excluded.boundary_geojson;
        UPDATE audit.etl_run SET status='Restored',ended_at=now() WHERE run_id=job;
    ELSE
        IF r.status<>'Running' OR head IS DISTINCT FROM predecessor
            OR EXISTS (SELECT FROM audit.quarantine WHERE run_id=job)
            OR EXISTS (SELECT FROM audit.rule_result WHERE run_id=job AND outcome='Reject')
            OR (SELECT count(*) FROM audit.rule_result WHERE run_id=job)<>10 THEN
            RAISE EXCEPTION 'Stale or incomplete candidate';
        END IF;
        SELECT details INTO STRICT controls FROM audit.event_log
         WHERE run_id=job AND event_type='tested';
        IF to_regclass('work.candidate')::oid IS DISTINCT FROM (controls->>'oid')::oid THEN
            RAISE EXCEPTION 'Candidate changed';
        END IF;
        DROP TABLE IF EXISTS work.previous_zones;
        CREATE TABLE work.previous_zones AS SELECT * FROM dds.dim_zone;
        INSERT INTO dds.dim_zone SELECT * FROM work.dim_zone_candidate
        ON CONFLICT (location_id) DO UPDATE SET
            zone_name=excluded.zone_name,borough=excluded.borough,service_zone=excluded.service_zone,
            lookup_file_id=excluded.lookup_file_id,lookup_ordinal=excluded.lookup_ordinal,
            shape_file_id=excluded.shape_file_id,shape_ordinal=excluded.shape_ordinal,
            boundary_geojson=excluded.boundary_geojson;
        IF has_previous THEN
            EXECUTE format('ALTER TABLE dds.fact_yellow_trip DETACH PARTITION dds.%I',child);
            EXECUTE format('ALTER TABLE dds.%I RENAME TO %I',child,prior);
            EXECUTE format('ALTER TABLE dds.%I SET SCHEMA work',prior);
        END IF;
        EXECUTE format('ALTER TABLE work.candidate RENAME TO %I',child);
        EXECUTE format('ALTER TABLE work.%I SET SCHEMA dds',child);
        UPDATE audit.etl_run SET status='Published' WHERE run_id=job;
    END IF;
    IF NOT undo OR has_previous THEN
        EXECUTE format('ALTER TABLE dds.fact_yellow_trip ATTACH PARTITION dds.%I FOR VALUES FROM (%L) TO (%L)',
                       child,r.source_month,next_month);
    END IF;
    INSERT INTO audit.event_log(run_id,flow_name,event_type,status,details)
    VALUES(job,'publish_month',CASE WHEN undo THEN 'restore' ELSE 'publish' END,'Success',
           jsonb_build_object('previous',predecessor,'child',child,
                              'archive',CASE WHEN has_previous THEN prior END,'controls',controls));
END $$;
