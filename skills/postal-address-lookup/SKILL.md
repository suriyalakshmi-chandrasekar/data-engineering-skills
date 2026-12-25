---
name: postal-address-lookup
description: Validate and complete city, state and postal code data with the open GeoNames postal files. Use for address checks, ZIP to city lookups, US and Canadian postal codes, lost leading zeros, and places that share a name or a ZIP across a state border.
license: MIT
---

# Postal address lookup

Do not build address reference data from your own transactions. They contain the same mistakes you are trying to find.

## Steps

1. Download the country file from [GeoNames](https://download.geonames.org/export/zip/) and store it as a reference table with its load date. The licence is CC BY 4.0, so credit GeoNames.
2. Load it with `PostalLookup` and call `check(country, city, state, postal)`.
3. Act on the reason, not only on pass or fail:

| Result | Usual cause | What to do |
|---|---|---|
| `ok` | | Use it |
| `unknown postal code` | Typo, or a new code | Refresh the file, then ask the owner |
| `postal code is in another state` | Wrong state, or a border town | Review |
| `city and postal code do not match` | Mixed up rows | Review |
| `unknown city name for this state` | Suburb or local name | Use the postal code, keep the original text |

## Rules that matter

- **Always match on city and state together.** Many states have a city with the same name, and one ZIP can cover places in two states.
- **Store postal codes as text.** Spreadsheets turn `00501` into `501`. The lookup restores US zeros.
- **Canada:** the standard file holds only the first three characters, so a match confirms the area and not the full code.
- Keep the original value next to the corrected one.

The sample file uses made-up places.
