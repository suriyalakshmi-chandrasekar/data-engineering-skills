-- The same log as a Delta table
CREATE TABLE IF NOT EXISTS demo.ops.run_log (
  job STRING, layer STRING, started_at TIMESTAMP, ended_at TIMESTAMP,
  status STRING, kind STRING, message STRING, fingerprint STRING, notified BOOLEAN
);

-- What fails most, last 30 days
SELECT job, kind, count(*) AS failures, max(ended_at) AS last_seen
FROM demo.ops.run_log
WHERE status = 'FAILED' AND ended_at > current_timestamp() - INTERVAL 30 DAYS
GROUP BY job, kind
ORDER BY failures DESC;
