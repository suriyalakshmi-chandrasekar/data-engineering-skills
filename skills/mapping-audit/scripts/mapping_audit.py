"""Explain why a reference mapping (department, region, product...) loses or multiplies amounts.

python mapping_audit.py ../examples/facts.csv ../examples/mapping.csv --key unit --value group --amount amount
"""
import argparse
import csv
import re
import sys
import unicodedata
from collections import defaultdict

DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d"), "-")


def normalise(text):
    """Same text to a person, same text to a join."""
    text = unicodedata.normalize("NFKC", text or "").translate(DASHES)
    text = re.sub(r"\s*-\s*", " - ", text)
    return re.sub(r"\s+", " ", text).strip().casefold()


def audit(facts, mapping, key, value, amount):
    exact, loose = defaultdict(list), defaultdict(set)
    for row in mapping:
        exact[row[key]].append(row[value])
        loose[normalise(row[key])].add(row[key])

    source_total = joined_total = 0.0
    unmapped = defaultdict(float)
    for row in facts:
        amt = float(row[amount])
        source_total += amt
        joined_total += amt * len(exact.get(row[key], []))
        if row[key] not in exact:
            unmapped[row[key]] += amt

    used = {row[key] for row in facts}
    return {
        "source_total": round(source_total, 2),
        "joined_total": round(joined_total, 2),
        "unmapped": [
            {"key": k, "amount": round(v, 2), "did_you_mean": sorted(loose.get(normalise(k), []))}
            for k, v in sorted(unmapped.items(), key=lambda kv: -abs(kv[1]))
        ],
        # More than one row per key multiplies every matching fact row.
        "duplicate_keys": {k: v for k, v in exact.items() if len(v) > 1},
        "unused_keys": sorted(set(exact) - used),
    }


def _show(text):
    """Print odd characters as codes, so a long dash is visible."""
    print(text.encode("ascii", "backslashreplace").decode())


def _read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("facts")
    p.add_argument("mapping")
    p.add_argument("--key", required=True)
    p.add_argument("--value", required=True)
    p.add_argument("--amount", required=True)
    a = p.parse_args(argv)
    r = audit(_read(a.facts), _read(a.mapping), a.key, a.value, a.amount)
    print(f"source total {r['source_total']}, after join {r['joined_total']}")
    for u in r["unmapped"]:
        hint = f" -> looks like {u['did_you_mean']}" if u["did_you_mean"] else " -> no similar key"
        _show(f"UNMAPPED  {u['key']}  {u['amount']}{hint}")
    for k, v in r["duplicate_keys"].items():
        _show(f"DUPLICATE {k}  maps to {v}")
    for k in r["unused_keys"]:
        _show(f"UNUSED    {k}")
    return 1 if r["unmapped"] or r["duplicate_keys"] else 0


if __name__ == "__main__":
    sys.exit(main())
