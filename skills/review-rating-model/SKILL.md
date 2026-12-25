---
name: review-rating-model
description: Model performance review data from an HR review tool into one trusted rating per employee per cycle. Use when designing a dim_review table, linking a review tool to the HR system, handling calibrated ratings, or preparing ratings for people analytics.
license: MIT
---

# Review rating model

Review tools store many rows per person: self reviews, peer reviews, drafts and calibrated results. Analytics needs one.

## Design

| Decision | Choice | Why |
|---|---|---|
| Grain | One row per employee per annual cycle | Matches how the business talks about ratings |
| Which rating | Calibrated only | Uncalibrated scores are not comparable between managers |
| Employee key | The HR system's ID, held on the review tool's user record | Names and emails change |
| Two calibrated ratings | Send to exceptions, do not pick one | It is a data problem for the HR owner, not a tie to break in SQL |

`sql/dim_review.sql` builds the table and `sql/review_exceptions.sql` lists what a person must resolve. Both use plain SQL and are tested on SQLite.

## Before you build

- Ask whether the connector does incremental loads. If it reloads everything, run it only around the review cycle.
- Agree what each rating number means, and whether the scale changed between years.
- Ratings are sensitive. Apply the [people-data-privacy](../people-data-privacy/SKILL.md) skill before anyone queries the table.
