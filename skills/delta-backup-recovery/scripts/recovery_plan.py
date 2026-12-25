"""Check Delta retention against recovery targets and generate the SQL to fix, back up and restore.

python recovery_plan.py ../examples/policy.json
"""
import json
import re
import sys

NAME = re.compile(r"^[A-Za-z_]\w*(\.[A-Za-z_]\w*){2}$")
TIMESTAMP = re.compile(r"^\d{4}-\d\d-\d\d( \d\d:\d\d(:\d\d)?)?$")


def _name(table):
    if not NAME.match(table):
        raise ValueError(f"expected catalog.schema.table, got {table!r}")
    return table


def check(policy):
    """Return the problems that would stop a restore inside the promised window."""
    need = policy["recovery_window_days"]
    problems = []
    if policy["deleted_file_retention_days"] < need:
        problems.append("data files can be vacuumed before the recovery window ends")
    if policy["log_retention_days"] < need:
        problems.append("history can be cleaned up before the recovery window ends")
    if policy.get("survive_table_loss") and not policy.get("backup_table"):
        problems.append("time travel does not survive a lost table or region: add a backup_table")
    return problems


def retention_sql(policy):
    days = policy["recovery_window_days"]
    return (
        f"ALTER TABLE {_name(policy['table'])} SET TBLPROPERTIES (\n"
        f"  'delta.logRetentionDuration' = 'interval {int(days)} days',\n"
        f"  'delta.deletedFileRetentionDuration' = 'interval {int(days)} days'\n);"
    )


def backup_sql(policy):
    """Re-running a deep clone copies only what changed since the last run."""
    return (
        f"CREATE OR REPLACE TABLE {_name(policy['backup_table'])}\n"
        f"DEEP CLONE {_name(policy['table'])};"
    )


def restore_sql(table, timestamp):
    """Look first, restore second: the preview query comes before the RESTORE."""
    if not TIMESTAMP.match(timestamp):
        raise ValueError(f"expected 'YYYY-MM-DD HH:MM:SS', got {timestamp!r}")
    table = _name(table)
    return (
        f"DESCRIBE HISTORY {table};\n"
        f"SELECT count(*) FROM {table} TIMESTAMP AS OF '{timestamp}';\n"
        f"RESTORE TABLE {table} TO TIMESTAMP AS OF '{timestamp}';"
    )


def main(path):
    failed = False
    with open(path, encoding="utf-8") as f:
        policies = json.load(f)
    for policy in policies:
        problems = check(policy)
        failed = failed or bool(problems)
        print(f"-- {policy['table']}: {'; '.join(problems) or 'OK'}")
        if problems:
            print(retention_sql(policy))
        if policy.get("backup_table"):
            print(backup_sql(policy))
        print()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
