\set ON_ERROR_STOP on
BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE audit.etl_run IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
    IF EXISTS (SELECT FROM audit.etl_run WHERE status IN ('Running','Published')) THEN
        RAISE EXCEPTION 'Finish or recover the active ETL run before migrating';
    END IF;
END $$;
ALTER TABLE audit.etl_run
    DROP CONSTRAINT IF EXISTS etl_run_source_month_check,
    ADD CONSTRAINT etl_run_source_month_check CHECK (extract(day FROM source_month)=1);
\ir ../init/06_publication.sql
COMMIT;
