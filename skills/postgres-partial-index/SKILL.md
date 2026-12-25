---
name: postgres-partial-index
description: Speed up a slow paged grid or list screen in PostgreSQL or Databricks Lakebase with a partial index. Use for fixed filters over a large table, ORDER BY with LIMIT, slow total counts, bitmap heap scans and index-only scans.
license: MIT
---

# Partial index for a paged grid

A grid that always applies the same filter ("open and not deleted") should not read the closed rows. Index only the rows the screen can show, in the order it shows them.

```sql
CREATE INDEX order_line_open_idx ON order_line (product_id, id)
WHERE status = 'OPEN' AND NOT is_deleted;
```

## Steps

1. Get the real query from the application, with real values, and run `EXPLAIN (ANALYZE, BUFFERS)` on a replica.
2. Put the **fixed** filters in the index `WHERE`. Put the sort columns in the index, ending with a unique column so that paging is stable.
3. Create it, run `VACUUM (ANALYZE)`, and measure again.
4. **Measure the total count separately.** The first page stops after 50 rows, but `count(*)` has to visit every match. It becomes fast only if it can use an index-only scan, which needs a recent vacuum. If it is still slow, load the count after the page, cache it, or show "1,000+".
5. Keep the `CREATE INDEX` with the table's load code. An index made by hand disappears when the table is rebuilt.

`sql/demo.sql` shows this on 300,000 made-up rows and fails if the planner does not use the index. CI runs it on Postgres 16.

## Watch out for

- The query must repeat the index filter. If the app's constants change, the index silently stops being used.
- A filter sent as a parameter (`status = $1`) may not match in a generic plan. Keep fixed filters as literals.
- `CREATE INDEX CONCURRENTLY` avoids blocking writes, but not on a partitioned parent table. Build it on each partition and attach.
- Every index slows writes and bulk loads a little.
