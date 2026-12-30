BEGIN READ ONLY;

SELECT run_id, source_month, status, ended_at - started_at AS elapsed
FROM audit.etl_run
WHERE status = 'Success'
  AND source_month >= DATE '2023-01-01' AND source_month < DATE '2026-01-01'
ORDER BY run_id;

WITH times AS (
    SELECT e.run_id, e.flow_name, min(e.event_at) AS started, max(e.event_at) AS ended
    FROM audit.event_log e
    JOIN audit.etl_run r USING (run_id)
    WHERE r.status = 'Success' AND e.status <> 'Failed'
      AND r.source_month >= DATE '2023-01-01' AND r.source_month < DATE '2026-01-01'
    GROUP BY e.run_id, e.flow_name
)
SELECT flow_name, round(sum(extract(epoch FROM ended - started)), 2) AS seconds
FROM times
GROUP BY flow_name
ORDER BY flow_name;

COMMIT;
