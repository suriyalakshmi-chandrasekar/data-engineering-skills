"""Turn a hand-edited shared sheet into clean rows, exceptions with reasons, and a change list.

python sheet_validator.py ../examples/sheet.csv ../examples/rules.json
"""
import csv
import hashlib
import json
import re
import sys
from datetime import datetime


def clean(text):
    return re.sub(r"\s+", " ", (text or "").replace("\u00a0", " ")).strip()


def map_headers(headers, aliases):
    """People rename columns. Map known names, and stop if a needed one is missing."""
    lookup = {clean(a).casefold(): col for col, names in aliases.items() for a in [col, *names]}
    found = {h: lookup[clean(h).casefold()] for h in headers if clean(h).casefold() in lookup}
    missing = sorted(set(aliases) - set(found.values()))
    if missing:
        raise ValueError(f"columns missing from the sheet: {missing}")
    if len(set(found.values())) != len(found):
        raise ValueError("two sheet columns map to the same field")
    return found


def parse_date(text, formats):
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def validate(rows, rules):
    """Return (valid, exceptions). Every input row lands in exactly one of them, unless it is blank."""
    if not rows:
        return [], []
    names = map_headers(rows[0].keys(), rules["columns"])
    valid, exceptions, first_seen = [], [], {}
    for line, raw in enumerate(rows, start=2):  # line 1 is the header
        row = {field: clean(raw[h]) for h, field in names.items()}
        if not any(row.values()):
            continue
        reasons = [f"{c} is empty" for c in rules.get("required", []) if not row[c]]
        for col in rules.get("dates", []):
            if row[col]:
                parsed = parse_date(row[col], rules["date_formats"])
                if parsed:
                    row[col] = parsed
                else:
                    reasons.append(f"{col} is not a known date: {row[col]}")
        for col in rules.get("numbers", []):
            if row[col]:
                try:
                    row[col] = float(row[col].replace(",", ""))
                except ValueError:
                    reasons.append(f"{col} is not a number: {row[col]}")
        start, end = rules.get("date_range", (None, None))
        if start and not reasons and row[start] and row[end] and row[start] > row[end]:
            reasons.append(f"{start} is after {end}")
        key = tuple(str(row[c]).casefold() for c in rules["key"])
        if not reasons and key in first_seen:
            reasons.append(f"same key as line {first_seen[key]}")
        if reasons:
            exceptions.append({"line": line, "reasons": reasons, **row})
        else:
            first_seen[key] = line
            valid.append(row)
    return valid, exceptions


def fingerprint(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def diff(previous, current, key):
    """The sheet has no reliable 'last updated', so compare content with the last good load."""
    def index(rows):
        return {tuple(str(r[c]).casefold() for c in key): fingerprint(r) for r in rows}

    old, new = index(previous), index(current)
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(k for k in new.keys() & old.keys() if new[k] != old[k]),
    }


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        sheet = list(csv.DictReader(f))
    with open(sys.argv[2], encoding="utf-8") as f:
        ok, bad = validate(sheet, json.load(f))
    print(f"{len(ok)} valid, {len(bad)} exceptions")
    for b in bad:
        print(f"line {b['line']}: {'; '.join(b['reasons'])}")
