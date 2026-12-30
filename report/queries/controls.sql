BEGIN READ ONLY;

SELECT source_month,
       count(*) AS records,
       count(*) FILTER (WHERE total_amount < 0) AS negative_rows,
       count(*) FILTER (WHERE payment_sk = -1) AS unknown_payment,
       sum(passenger_count) AS reported_passengers,
       count(*) FILTER (WHERE passenger_count IS NULL) AS unknown_passengers,
       count(*) FILTER (WHERE passenger_count = 0) AS reported_zero,
       count(*) FILTER (WHERE NOT is_valid_duration) AS invalid_duration,
       count(*) FILTER (WHERE NOT is_valid_speed) AS invalid_speed,
       count(*) FILTER (WHERE is_reversal_candidate) AS reversal_candidates,
       count(*) FILTER (WHERE NOT is_complete_monetary) AS incomplete,
       count(*) FILTER (WHERE abs(component_residual) > 0.01) AS unbalanced,
       count(*) FILTER (WHERE pickup_outside_file_month) AS outside_source,
       sum(gross_trip_revenue) AS positive_amount,
       sum(least(total_amount, 0)) AS negative_amount,
       sum(net_trip_revenue) AS signed_amount
FROM dds.v_yellow_trip
WHERE source_month >= DATE '2023-01-01' AND source_month < DATE '2026-01-01'
GROUP BY source_month
ORDER BY source_month;

WITH scope AS (
    SELECT source_month FROM audit.current_month
    WHERE status = 'Success' AND source_month >= DATE '2023-01-01' AND source_month < DATE '2026-01-01'
)
SELECT s.source_month AS event_month,
       count(*) AS records,
       sum(f.passenger_count) AS reported_passengers,
       count(f.passenger_count) AS known,
       count(*) FILTER (WHERE f.pickup_outside_file_month) AS outside_source,
       sum(f.net_trip_revenue) AS signed_amount
FROM dds.v_yellow_trip f
LEFT JOIN scope s ON date_trunc('month', f.pickup_ts)::date = s.source_month
WHERE f.source_month >= DATE '2023-01-01' AND f.source_month < DATE '2026-01-01'
GROUP BY s.source_month
ORDER BY s.source_month;

COMMIT;
