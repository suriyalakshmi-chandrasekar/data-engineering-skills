"""Checks to run before people data leaves the restricted layer. Standard library only."""
import hashlib
import hmac
import re
from collections import defaultdict

IDENTIFIERS = re.compile(
    r"(^|_)(name|first_name|last_name|email|phone|mobile|address|dob|birth_date|ssn|national_id|employee_id|user_id)$"
)
FREE_TEXT = re.compile(r"(^|_)(comment|comments|feedback|answer|answers|note|notes|response_text)$")


def pseudonym(value, key):
    """Stable join key. Keep the secret out of the served catalog, or it can be reversed by guessing IDs."""
    if len(key) < 32:
        raise ValueError("use a secret of at least 32 bytes")
    return hmac.new(key, str(value).encode(), hashlib.sha256).hexdigest()


def check_columns(columns, allowed=()):
    """Return columns that must not be in a served table."""
    problems = {}
    for col in columns:
        if col in allowed:
            continue
        if IDENTIFIERS.search(col.lower()):
            problems[col] = "direct identifier"
        elif FREE_TEXT.search(col.lower()):
            problems[col] = "free text can identify the writer"
    return problems


def suppress(rows, parent, count, measures, min_n=5):
    """Hide small groups, and enough neighbours that the hidden value cannot be worked out from the total.

    Returns (rows, parents whose total must be hidden too).
    """
    out = [dict(r, suppressed=0 < r[count] < min_n) for r in rows]
    by_parent = defaultdict(list)
    for r in out:
        by_parent[r[parent]].append(r)

    hide_total = set()
    for name, group in by_parent.items():
        hidden = [r for r in group if r["suppressed"]]
        spare = sorted((r for r in group if not r["suppressed"] and r[count] > 0), key=lambda r: r[count])
        while hidden and (len(hidden) < 2 or sum(r[count] for r in hidden) < min_n):
            if not spare:
                hide_total.add(name)
                break
            spare[0]["suppressed"] = True
            hidden.append(spare.pop(0))

    for r in out:
        if r["suppressed"]:
            for col in (count, *measures):
                r[col] = None
    return out, hide_total
