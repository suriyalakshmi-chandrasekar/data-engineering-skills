-- psql -v ON_ERROR_STOP=1 -f demo.sql   Uses its own schema and made-up rows. Fails if the index is not used.
DROP SCHEMA IF EXISTS partial_index_demo CASCADE;
CREATE SCHEMA partial_index_demo;
SET search_path = partial_index_demo;

CREATE TABLE order_line AS
SELECT g AS id, g % 50000 AS order_id, (g::bigint * 7919) % 100000 AS product_id,
       CASE WHEN g % 50 = 0 THEN 'OPEN' ELSE 'CLOSED' END AS status,
       g % 40 = 0 AS is_deleted, repeat('x', 200) AS details
FROM generate_series(1, 300000) g;
ANALYZE order_line;

\echo '--- before'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM order_line WHERE status = 'OPEN' AND NOT is_deleted ORDER BY product_id, id LIMIT 50;

CREATE INDEX order_line_open_idx ON order_line (product_id, id)
WHERE status = 'OPEN' AND NOT is_deleted;
VACUUM (ANALYZE) order_line;

\echo '--- after: first page'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM order_line WHERE status = 'OPEN' AND NOT is_deleted ORDER BY product_id, id LIMIT 50;

\echo '--- after: total count'
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT count(*) FROM order_line WHERE status = 'OPEN' AND NOT is_deleted;

DO $$
DECLARE plan json;
BEGIN
  EXECUTE 'EXPLAIN (FORMAT JSON) SELECT * FROM order_line WHERE status = ''OPEN'' AND NOT is_deleted ORDER BY product_id, id LIMIT 50' INTO plan;
  ASSERT plan::text LIKE '%order_line_open_idx%', 'first page does not use the partial index';
  EXECUTE 'EXPLAIN (FORMAT JSON) SELECT count(*) FROM order_line WHERE status = ''OPEN'' AND NOT is_deleted' INTO plan;
  ASSERT plan::text LIKE '%Index Only Scan%', 'count is not an index-only scan';
  EXECUTE 'EXPLAIN (FORMAT JSON) SELECT * FROM order_line WHERE status = ''CLOSED'' ORDER BY product_id, id LIMIT 50' INTO plan;
  ASSERT plan::text NOT LIKE '%order_line_open_idx%', 'a different filter must not use the partial index';
END $$;

DROP SCHEMA partial_index_demo CASCADE;
\echo 'all checks passed'
