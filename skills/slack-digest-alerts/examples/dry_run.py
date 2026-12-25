"""python dry_run.py  (prints instead of posting, made-up accounts)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from slack_digest import approval_code, build, send  # noqa: E402

rows = [{"account": "Acorn Foods", "actual": 82, "target": 100}, {"account": "Birch Paper", "actual": 5, "target": 0}]
messages, unrouted = build("March 2026", rows, {"Acorn Foods": "C-ACORN"})
send(messages, lambda channel, text, blocks: print(f"[{channel}]\n{text}"), test_channel="C-TEST")
print("no channel for:", unrouted)
print("approve with:", approval_code(messages))
