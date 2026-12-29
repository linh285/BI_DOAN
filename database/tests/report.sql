SELECT version();
SELECT run_id,source_month,status,trip_file_id,rule_snapshot #>> '{speed,parameters,mph}' AS mph
FROM audit.etl_run ORDER BY run_id;
SELECT source_month,file_id,count(*) AS rows,min(row_ordinal),max(row_ordinal),
       sum(net_trip_revenue) AS net,sum(gross_trip_revenue) AS gross,
       count(*) FILTER(WHERE passenger_count IS NULL) AS missing_passengers,
       count(*) FILTER(WHERE is_reversal_candidate) AS reversal_candidates,
       count(*) FILTER(WHERE is_valid_speed) AS eligible_speeds
FROM dds.v_yellow_trip GROUP BY 1,2 ORDER BY 1;
SELECT run_id, count(*) AS checks, count(*) FILTER(WHERE outcome='Reject') AS rejects
FROM audit.rule_result GROUP BY run_id ORDER BY run_id;
SELECT run_id,event_type,rows_affected,details->>'tests' AS tests
FROM audit.event_log WHERE event_type IN ('tested','publish','restore','verified') ORDER BY event_id;
SELECT count(*) AS zones,count(boundary_geojson) AS polygons FROM dds.dim_zone WHERE zone_sk>0;
SELECT has_table_privilege('bi_reader','dds.v_yellow_trip','SELECT') AS report_access,
       has_table_privilege('bi_reader','audit.quarantine','SELECT') AS quarantine_access,
       has_table_privilege('bi_reader','dds.fact_yellow_trip','INSERT') AS fact_write;
