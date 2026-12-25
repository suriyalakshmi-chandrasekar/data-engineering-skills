---
name: people-data-privacy
description: Privacy rules for HR and people analytics, including turnover models built from HR, performance and survey data. Use when deciding who may see what, masking columns, pseudonymising IDs, suppressing small groups, or reviewing a served table before release.
license: MIT
---

# People data privacy

**The rule in one line:** a few named engineers may see the ingredients so they can prepare them. Everyone else sees only the finished dish.

## Layers

| Layer | Who | What is allowed |
|---|---|---|
| Restricted | Named people only | Raw HR, performance and survey rows |
| Curated | The pipeline and model | Pseudonymous key, features, no free text |
| Served | Business users | Groups of at least `min_n` people, no IDs |

## Steps

1. **Agree the purpose first**, in writing, with HR and legal. Do not add a source because it is available. Email content and sentiment need their own decision.
2. **Mask at the table** (`sql/column_mask.sql`), not in each dashboard.
3. **Pseudonymise** the employee key with `pseudonym()` and keep the secret in a secret store. A plain hash of an ID is easy to reverse by trying every ID.
4. **Check the served columns** with `check_columns()`. Fail the job if it returns anything.
5. **Suppress small groups** with `suppress()`. Hiding one small group is not enough: the reader can subtract the others from the total. The function hides a second group too, or tells you to hide the total.

## For a turnover model

- An individual risk score is itself sensitive. Decide who sees it before building it.
- Keep protected attributes out of the features, and check results by group for bias.
- Say what it is for (support and retention) and what it is not for (pay or dismissal decisions).

## Limits

These checks do not cover repeated queries over time, or a group where everyone has the same value. They support a legal and privacy review. They do not replace one.
