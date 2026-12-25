"""Audit a sprint board export (CSV) against simple delivery rules.

python board_audit.py ../examples/board.csv --today 2026-03-16 --capacity 13
"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date


def audit(items, today, capacity=13):
    """today is a date. Dates in the export are ISO text, or empty. Returns a list of (key, finding)."""
    by_key = {i["key"]: i for i in items}
    findings, load = [], defaultdict(float)
    for i in items:
        key, done = i["key"], i["status"].casefold() == "done"
        parent = by_key.get(i["parent"])
        if i["type"] == "Sub-task" and not i["parent"]:
            findings.append((key, "sub-task has no parent story"))
        if i["parent"] and not parent:
            findings.append((key, f"parent {i['parent']} is not in this export"))
        if not i["assignee"]:
            findings.append((key, "no assignee"))
        elif parent and i["type"] == "Sub-task" and parent["assignee"] and parent["assignee"] != i["assignee"]:
            findings.append((key, "assignee differs from the parent story"))
        if done and not i["actual_end"]:
            findings.append((key, "done but has no actual end date"))
        if done and i["type"] == "Sub-task" and not float(i["logged_hours"] or 0):
            findings.append((key, "done but has no time logged"))
        if done and i["type"] == "Story":
            open_children = [c["key"] for c in items if c["parent"] == key and c["status"].casefold() != "done"]
            if open_children:
                findings.append((key, f"done but still has open items: {', '.join(open_children)}"))
        if not done and i["due"] and date.fromisoformat(i["due"]) < today:
            findings.append((key, f"overdue since {i['due']}"))
        if not i["due"]:
            findings.append((key, "no due date"))
        if i["type"] == "Story" and not done and i["assignee"]:
            load[i["assignee"]] += float(i["points"] or 0)
    findings += [(who, f"{pts:g} open points, over the limit of {capacity}")
                 for who, pts in sorted(load.items()) if pts > capacity]
    return findings


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("board")
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    p.add_argument("--capacity", type=float, default=13)
    a = p.parse_args(argv)
    with open(a.board, encoding="utf-8-sig", newline="") as f:
        items = list(csv.DictReader(f))
    findings = audit(items, a.today, a.capacity)
    clean = len(items) - len({k for k, _ in findings} & {i["key"] for i in items})
    print(f"{clean} of {len(items)} items have no findings")
    for key, text in findings:
        print(f"{key}: {text}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
