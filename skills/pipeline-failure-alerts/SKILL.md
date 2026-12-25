---
name: pipeline-failure-alerts
description: Add a central run log and failure emails to data pipelines. Use when jobs fail silently, when alerts are too noisy, when errors need sorting by cause, or when error text may contain passwords or tokens.
license: MIT
---

# Pipeline failure alerts

```python
log = RunLog(notify)              # notify(subject, body): email, Slack or anything else
with log.run("load_orders", "silver"):
    load_orders()                 # on failure: logged, owner told once, error raised again
```

## What it does

- **Logs every run**, including successes, so you can see when a job last worked.
- **Sorts failures by likely cause** (access, schema, connection, duplicate keys and so on), so the right person picks it up.
- **Sends one email per problem.** The same failure stays quiet for 6 hours by default. Numbers in the message are ignored when comparing.
- **Hides common secrets** in error text before saving or sending.
- **Raises the error again**, so the job still shows as failed.

## Steps

1. Use the platform's own job notifications first if they are enough. Add this when you need history, grouping or custom routing.
2. Store the log in one table for all pipelines (`sql/run_log.sql`). The Python class uses SQLite so that it can be tested anywhere.
3. Send alerts to a team address, not one person.
4. Review the monthly failure query and fix the top cause.

## Watch out for

- This cannot report a job that never started. Add a freshness check for that.
- Some jobs catch errors per table and finish green. Log each table as its own run.
- Redaction covers common patterns only. Do not print secrets in the first place.
