---
name: shared-sheet-validation
description: Build a dependable pipeline on a shared Google Sheet or Excel file that many people edit by hand. Use for renamed columns, mixed date formats, duplicate rows, missing keys, exception reports and detecting adds, changes and deletes without a timestamp.
license: MIT
---

# Shared sheet validation

You cannot stop people editing the sheet. You can stop a bad edit from reaching the reports, and tell the right person quickly.

## Steps

1. **Land the sheet as it is**, all columns as text, with the load time. You will need it when someone asks what the sheet said last Tuesday.
2. **Write the rules in a file** (`examples/rules.json`), so a new column name or date format is a config change.
3. **Validate** with `scripts/sheet_validator.py`. Every non-blank row is either valid or an exception with its line number and reasons. Nothing disappears.
4. **Compare with the last good load** using `diff()`. The sheet has no reliable update time or delete marker, so compare content by key.
5. **Send exceptions to the sheet's owner** in their words: line number, column, what is wrong.
6. **Check against the system of record.** A clean sheet can still disagree with what really happened.

## Stop the load when

- a needed column is missing
- the valid row count falls sharply from the last load (someone filtered, sorted or cleared the sheet)
- `removed` is much larger than usual

## Watch out for

- `01/02/2026` is two different dates. Agree one order with the owner. The validator uses the first format that fits, so never list both `%d/%m/%Y` and `%m/%d/%Y`.
- If a key column is edited, it looks like one delete and one add. That is correct, but tell the owner.
- When the rules keep changing, date each version and record who agreed to it.
