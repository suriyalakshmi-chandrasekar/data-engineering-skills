---
name: board-audit
description: Audit a Jira or other sprint board for delivery hygiene. Use to find overdue work, done items with no time or end date, sub-tasks without a story, open work under closed stories and people over capacity, and to write a fair audit summary.
license: MIT
---

# Board audit

The aim is a board people can trust, not a list of who did wrong.

## Steps

1. Export the sprint as CSV with these columns: `key, type, parent, status, assignee, points, logged_hours, due, actual_end`. Dates must be `YYYY-MM-DD`.
2. Run `scripts/board_audit.py board.csv --capacity 13`. Set the capacity to your team's own limit.
3. Check each finding with the owner before you share it. Some have a good reason.
4. Report in this order: what blocks delivery, what makes reports wrong, then tidying.
5. Run it again a week later and report what changed.

## Auditing another team

- Agree which rules apply. Their way of working may differ from yours.
- Share findings with the team lead first.
- Report counts and patterns. Leave names out of the summary.
