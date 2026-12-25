---
name: mapping-audit
description: Find the root cause when a report total is wrong because of a reference or hierarchy mapping (department, region, product, cost centre). Use for unmapped keys, hyphen or spacing mismatches, duplicate mapping rows, join fan-out and totals that do not reconcile.
license: MIT
---

# Mapping audit

A mapping table sits under every report, so one bad row moves many numbers. There are two failure types, and they can hide each other:

- **Unmapped keys** drop amounts (or push them into "Unknown").
- **Duplicate keys** multiply amounts.

## Steps

1. Run `scripts/mapping_audit.py` on the fact extract and the mapping. It compares the total before and after the join.
2. Start with the largest unmapped amount. `looks like` means the key exists but is typed differently: a long dash, a double space or different case.
3. For duplicates, ask the owner which row is right. Do not add `DISTINCT` or pick one at random, because that hides the question.
4. Fix the **mapping source**, then add the guard below so it cannot come back.
5. Rebuild every table that reads the mapping, not only the report where the error was seen.

## Guard to keep in the pipeline

```sql
-- Fail the load if one key maps to more than one row
SELECT unit, count(*) AS n FROM mapping GROUP BY unit HAVING count(*) > 1;

-- Fail the load if facts have no mapping
SELECT f.unit, sum(f.amount) AS amount
FROM facts f LEFT ANTI JOIN mapping m ON f.unit = m.unit
GROUP BY f.unit;
```

## Write the root cause down

What was wrong, since when, which totals moved and by how much, the fix, and the guard that now catches it.
