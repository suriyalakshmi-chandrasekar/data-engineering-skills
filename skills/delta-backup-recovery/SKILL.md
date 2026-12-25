---
name: delta-backup-recovery
description: Plan backup and point-in-time recovery for Delta Lake tables on Databricks. Use when asked about Delta retention, time travel, VACUUM safety, deep clone backups, RESTORE, disaster recovery or a recovery runbook.
license: MIT
---

# Delta backup and recovery

Time travel is only a recovery plan if the files are still there when you need them.

## Steps

1. **Agree the target per layer.** How far back must we go (recovery window), and must we survive losing the table itself? Bronze often keeps full history because it can rebuild everything after it. Gold can usually use a shorter window.
2. **Check retention.** Run `scripts/recovery_plan.py policy.json`. It exits with 1 if any table would miss its target. A restore needs both the data files (`delta.deletedFileRetentionDuration`, 7 days by default) and the history (`delta.logRetentionDuration`, 30 days by default). The shorter one decides.
3. **Add a copy where time travel is not enough.** Time travel lives inside the table. For a lost table, schema or region, use a scheduled `DEEP CLONE` in another location.
4. **Practise the restore** in a test catalog and write down how long it took. A plan nobody has run is a guess.

## Restore runbook

1. Pause the jobs that write to the table and its downstream tables.
2. `DESCRIBE HISTORY` to find the last good version and what broke it.
3. Query the old version with `TIMESTAMP AS OF` and check counts and totals.
4. `RESTORE TABLE`. This adds a new version, so the restore can also be undone.
5. Rebuild downstream tables, check them, then restart the jobs.

## Watch out for

- Longer retention costs storage, most of all on tables that are fully rewritten every day.
- Raising retention does not bring back files that `VACUUM` already removed.
- Streaming jobs that read the table can see restored rows as new data and process them twice. Plan for that before you restart them.
- Databricks Runtime 18.0 and above requires history retention to be at least as long as file retention. The generated SQL sets both to the same value.

Docs: [table history](https://docs.databricks.com/aws/en/delta/history), [clone](https://docs.databricks.com/aws/en/delta/clone), [vacuum](https://docs.databricks.com/aws/en/delta/vacuum)
