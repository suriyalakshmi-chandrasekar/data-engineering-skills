# Data engineering skills

[![ci](https://github.com/suriyalakshmi-chandrasekar/data-engineering-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/suriyalakshmi-chandrasekar/data-engineering-skills/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/Python-3.11-3776AB) ![license](https://img.shields.io/badge/license-MIT-green)

**Small, tested solutions to data engineering problems that courses rarely cover.** Each folder has a `SKILL.md` with the steps and the traps, plus code you can run.

A person can read them as short guides. An AI agent can load them as [Agent Skills](https://agentskills.io/specification).

## Skills

| Skill | The problem it solves |
|---|---|
| **Trustworthy data** | |
| [mapping-audit](skills/mapping-audit/SKILL.md) | A report total is wrong because of a hyphen, a missing key or a duplicate mapping row |
| [shared-sheet-validation](skills/shared-sheet-validation/SKILL.md) | A pipeline depends on a spreadsheet that many people edit by hand |
| [postal-address-lookup](skills/postal-address-lookup/SKILL.md) | City, state and ZIP do not agree, or a ZIP lost its leading zero |
| **People data** | |
| [review-rating-model](skills/review-rating-model/SKILL.md) | A review tool has many rows per person and analytics needs one trusted rating |
| [people-data-privacy](skills/people-data-privacy/SKILL.md) | HR data must be useful without exposing anyone, including in small groups |
| **Running it** | |
| [delta-backup-recovery](skills/delta-backup-recovery/SKILL.md) | Will time travel really be there when we need to restore? |
| [pipeline-failure-alerts](skills/pipeline-failure-alerts/SKILL.md) | Jobs fail silently, or send the same alert all night |
| [slack-digest-alerts](skills/slack-digest-alerts/SKILL.md) | Send business numbers to Slack without sending a wrong one |
| [postgres-partial-index](skills/postgres-partial-index/SKILL.md) | A paged grid over a large table is slow |
| **Working with a team** | |
| [board-audit](skills/board-audit/SKILL.md) | The sprint board does not match what is really happening |
| [skills-and-scoping-reviews](skills/skills-and-scoping-reviews/SKILL.md) | Templates for upskilling reviews and project scoping |

## Try one

Python 3.11, nothing to install:

```bash
python skills/mapping-audit/scripts/mapping_audit.py \
  skills/mapping-audit/examples/facts.csv skills/mapping-audit/examples/mapping.csv \
  --key unit --value group --amount amount
```

```
source total 450.0, after join 260.0
UNMAPPED  Retail \u2013 South  250.0 -> looks like ['Retail - South']
UNMAPPED  Kiosk  20.0 -> no similar key
DUPLICATE Online  maps to ['Digital', 'Marketplace']
UNUSED    Catalogue
UNUSED    Retail - South
```

Run the tests with `python -m unittest discover -s tests`. The Postgres demo runs in CI on Postgres 16.

## Good to know

- All names, places and numbers in the examples are made up.
- The Databricks SQL is a template. CI does not run it, so try it in a test catalog first.
- The scripts show the logic on small data. For large tables, move the same rules into Spark or SQL.

## Related

[metadata-driven-etl-framework](https://github.com/suriyalakshmi-chandrasekar/metadata-driven-etl-framework) · [databricks-autoloader-patterns](https://github.com/suriyalakshmi-chandrasekar/databricks-autoloader-patterns) · [lakebase-skills](https://github.com/suriyalakshmi-chandrasekar/lakebase-skills)
