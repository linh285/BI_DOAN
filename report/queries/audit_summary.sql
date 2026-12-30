BEGIN READ ONLY;

SELECT m.source_month, m.run_id, m.status, m.trip_file_id, m.lookup_file_id,
       m.shape_file_id, m.build_version, e.rows_affected, e.details->>'net' AS net
FROM audit.current_month m
JOIN audit.event_log e USING (run_id)
WHERE e.event_type='verified'
  AND m.source_month >= DATE '2023-01-01' AND m.source_month < DATE '2026-01-01'
ORDER BY m.source_month;

SELECT rule_code, version, sum(eligible_rows) AS checked, sum(violation_count) AS violations,
       string_agg(outcome, ', ' ORDER BY source_month) AS outcomes_by_month
FROM audit.rule_result JOIN audit.current_month USING (run_id)
WHERE source_month >= DATE '2023-01-01' AND source_month < DATE '2026-01-01'
GROUP BY rule_code, version ORDER BY rule_code;

SELECT flow_name, event_type, status, rows_affected, details
FROM audit.event_log
WHERE run_id = (SELECT run_id FROM audit.current_month WHERE source_month = DATE '2023-05-01')
  AND event_type IN ('registered','copy','quarantine','tested','publish','verified')
ORDER BY event_id;

SELECT source_month, count(*) AS trips, sum(total_amount) AS net,
       count(*) FILTER (WHERE is_historical_date_outlier) AS historical_outliers,
       count(*) FILTER (WHERE rate_sk = -1) AS missing_rate,
       count(*) FILTER (WHERE pickup_zone_sk = -1 OR dropoff_zone_sk = -1) AS missing_zone,
       count(*) FILTER (WHERE is_valid_speed) AS speed_sample,
       count(*) FILTER (WHERE NOT is_valid_duration AND is_valid_speed) AS inconsistent_flags,
       count(*) FILTER (WHERE passenger_count IS NULL AND rate_sk = -1 AND NOT is_complete_monetary) AS joint_missing
FROM dds.fact_yellow_trip
WHERE source_month >= DATE '2023-01-01' AND source_month < DATE '2026-01-01'
GROUP BY source_month ORDER BY source_month;

SELECT v.vendor_id, count(*) AS trips,
       count(*) FILTER (WHERE NOT f.is_valid_duration) AS invalid_duration,
       count(*) FILTER (WHERE f.pickup_ts = f.dropoff_ts) AS equal_times,
       count(*) FILTER (WHERE f.pickup_ts = f.dropoff_ts AND f.trip_distance > 0) AS equal_times_positive_distance
FROM dds.fact_yellow_trip f
JOIN dds.dim_vendor v USING (vendor_sk)
WHERE f.source_month >= DATE '2025-01-01' AND f.source_month < DATE '2026-01-01'
GROUP BY v.vendor_id ORDER BY v.vendor_id;

COMMIT;
