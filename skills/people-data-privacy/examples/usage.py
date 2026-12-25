"""python usage.py  (all numbers are made up)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from privacy_gate import check_columns, suppress  # noqa: E402

print(check_columns(["dept", "employee_id", "avg_score", "survey_comment"]))
rows = [
    {"division": "A", "dept": "A1", "people": 40, "leavers": 4},
    {"division": "A", "dept": "A2", "people": 3, "leavers": 1},
    {"division": "A", "dept": "A3", "people": 12, "leavers": 2},
]
safe, hide_total = suppress(rows, "division", "people", ["leavers"])
for r in safe:
    print(r)
print("hide totals for:", hide_total or "none")
