CREATE FUNCTION audit.record_check(job bigint, code text, population bigint, hits bigint)
RETURNS void LANGUAGE sql AS $$
    INSERT INTO audit.rule_result(run_id,rule_code,version,eligible_rows,violation_count,outcome)
    SELECT job, code, (rule_snapshot->code->>'version')::int, population, hits,
           CASE WHEN hits=0 THEN 'Pass' ELSE rule_snapshot->code->>'rule_action' END
    FROM audit.etl_run WHERE run_id=job
$$;

CREATE VIEW work.invalid_zones AS
WITH lookup AS (
    SELECT l.*, count(*) OVER (PARTITION BY location_id) AS copies
    FROM staging.zone_lookup l
), shapes AS (
    SELECT s.*, count(*) OVER (PARTITION BY location_id) AS copies,
           count(*) OVER (PARTITION BY object_id) AS object_copies
    FROM staging.zone_shape s
)
SELECT l.file_id,l.row_ordinal,to_jsonb(l) AS payload
FROM lookup l
WHERE copies<>1 OR location_id IS NULL OR location_id NOT BETWEEN 1 AND 265
   OR nullif(zone_name,'') IS NULL OR nullif(borough,'') IS NULL
   OR (location_id<=263 AND NOT EXISTS (SELECT FROM shapes s WHERE s.location_id=l.location_id))
UNION ALL
SELECT s.file_id,s.row_ordinal,to_jsonb(s)-'geometry_wkb'
FROM shapes s
WHERE copies<>1 OR object_copies<>1 OR object_id IS NULL OR location_id IS NULL
   OR location_id NOT BETWEEN 1 AND 263 OR geometry_valid IS NOT TRUE
   OR NOT EXISTS (SELECT FROM work.geometry g WHERE (g.file_id,g.row_ordinal)=(s.file_id,s.row_ordinal))
   OR NOT EXISTS (SELECT FROM lookup l WHERE (l.location_id,l.borough,l.zone_name)=(s.location_id,s.borough,s.zone_name));

CREATE FUNCTION work.safe_decimal(x double precision)
RETURNS boolean IMMUTABLE LANGUAGE sql AS $$
    SELECT x IS NULL OR (abs(x)<100000000 AND abs(x-round(x::numeric,2)::float8)<=1e-8
                         AND abs(round(x::numeric,2))<=99999999.99)
$$;

CREATE FUNCTION audit.validate_input(job bigint) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE
    n bigint;
    rejected bigint;
    refs bigint;
BEGIN
    SELECT count(*) INTO n FROM staging.yellow_trip;
    INSERT INTO audit.quarantine(run_id,file_id,row_ordinal,rule_codes,rejected_row)
    SELECT job,file_id,row_ordinal,ARRAY['references'],payload FROM work.invalid_zones
    UNION ALL
    SELECT job,file_id,row_ordinal,reasons,to_jsonb(e)-'reasons'
    FROM (
        SELECT t.*, array_remove(ARRAY[
            CASE WHEN passenger_count NOT BETWEEN 0 AND 32767 OR passenger_count<>trunc(passenger_count)
                OR rate_code<>trunc(rate_code) OR rate_code NOT BETWEEN -2147483648 AND 2147483647
                OR NOT (work.safe_decimal(trip_distance) AND work.safe_decimal(fare_amount)
                  AND work.safe_decimal(extra) AND work.safe_decimal(mta_tax)
                  AND work.safe_decimal(tip_amount) AND work.safe_decimal(tolls_amount)
                  AND work.safe_decimal(improvement_surcharge) AND work.safe_decimal(total_amount)
                  AND work.safe_decimal(congestion_surcharge) AND work.safe_decimal(airport_fee)
                  AND work.safe_decimal(cbd_congestion_fee))
                OR abs(extract(epoch FROM dropoff_ts-pickup_ts))>=10000000000
                THEN 'numeric' END,
            CASE WHEN (vendor_id IS NOT NULL AND NOT EXISTS
                   (SELECT FROM work.vendor v WHERE v.vendor_id=t.vendor_id
                    AND t.source_month>=v.valid_from AND (v.valid_to IS NULL OR t.source_month<v.valid_to)))
                OR (rate_code IS NOT NULL AND NOT EXISTS (SELECT FROM work.rate r WHERE r.rate_code=t.rate_code))
                OR (payment_type IS NOT NULL AND NOT EXISTS (SELECT FROM work.payment p WHERE p.payment_type=t.payment_type))
                OR (pickup_ts::date NOT BETWEEN DATE '1970-01-01' AND DATE '2041-12-31')
                OR (dropoff_ts::date NOT BETWEEN DATE '1970-01-01' AND DATE '2041-12-31')
                OR (pickup_location_id IS NOT NULL AND pickup_location_id NOT BETWEEN 1 AND 265)
                OR (dropoff_location_id IS NOT NULL AND dropoff_location_id NOT BETWEEN 1 AND 265)
                THEN 'codes' END
        ],NULL) AS reasons
        FROM staging.yellow_trip t
    ) e
    WHERE cardinality(reasons)>0;
    SELECT count(*) INTO rejected FROM audit.quarantine WHERE run_id=job;
    SELECT count(*) INTO refs FROM audit.quarantine WHERE run_id=job AND 'references'=ANY(rule_codes);
    PERFORM audit.record_check(job,'references',
        (SELECT count(*) FROM staging.zone_lookup)+(SELECT count(*) FROM staging.zone_shape)+1,
        refs + CASE WHEN (SELECT count(*) FROM staging.zone_lookup)=265
                      AND (SELECT count(*) FROM staging.zone_shape)=263 THEN 0 ELSE 1 END);
    PERFORM audit.record_check(job,'numeric',n,
        (SELECT count(*) FROM audit.quarantine WHERE run_id=job AND 'numeric'=ANY(rule_codes)));
    PERFORM audit.record_check(job,'codes',n,
        (SELECT count(*) FROM audit.quarantine WHERE run_id=job AND 'codes'=ANY(rule_codes)));
    RETURN rejected;
END $$;
