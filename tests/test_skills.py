import json
import re
import sqlite3
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
for scripts in SKILLS.glob("*/scripts"):
    sys.path.insert(0, str(scripts))

import board_audit  # noqa: E402
import mapping_audit  # noqa: E402
import privacy_gate  # noqa: E402
import recovery_plan  # noqa: E402
import sheet_validator  # noqa: E402
import slack_digest  # noqa: E402
from postal_lookup import PostalLookup  # noqa: E402
from run_log import RunLog, classify, fingerprint, redact  # noqa: E402


class SkillFiles(unittest.TestCase):
    def test_frontmatter_and_links(self):
        for folder in SKILLS.iterdir():
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertRegex(text, rf"^---\nname: {folder.name}\ndescription: .{{40,1024}}\n")
            for link in re.findall(r"\]\((?!http)([^)]+)\)", text):
                self.assertTrue((folder / link).exists(), f"{folder.name}: {link}")
            for path in re.findall(r"`((?:scripts|sql|examples)/[\w./]+)", text):
                self.assertTrue((folder / path).exists(), f"{folder.name}: {path}")


class Recovery(unittest.TestCase):
    policy = {"table": "a.b.c", "recovery_window_days": 30, "deleted_file_retention_days": 7, "log_retention_days": 30}

    def test_short_file_retention_is_a_problem(self):
        self.assertEqual(len(recovery_plan.check(self.policy)), 1)
        self.assertEqual(recovery_plan.check({**self.policy, "deleted_file_retention_days": 30}), [])

    def test_table_loss_needs_a_backup(self):
        p = {**self.policy, "deleted_file_retention_days": 30, "survive_table_loss": True}
        self.assertIn("backup_table", recovery_plan.check(p)[0])

    def test_restore_previews_first_and_rejects_bad_input(self):
        sql = recovery_plan.restore_sql("a.b.c", "2026-03-01 06:00:00")
        self.assertLess(sql.index("SELECT count"), sql.index("RESTORE"))
        for table, ts in [("a.b.c; DROP TABLE x", "2026-03-01"), ("a.b.c", "x' OR 1=1")]:
            with self.assertRaises(ValueError):
                recovery_plan.restore_sql(table, ts)


class Mapping(unittest.TestCase):
    def test_finds_dash_mismatch_and_fan_out(self):
        ex = SKILLS / "mapping-audit/examples"
        r = mapping_audit.audit(mapping_audit._read(ex / "facts.csv"), mapping_audit._read(ex / "mapping.csv"),
                                "unit", "group", "amount")
        self.assertEqual((r["source_total"], r["joined_total"]), (450, 260))
        self.assertEqual(r["unmapped"][0]["did_you_mean"], ["Retail - South"])
        self.assertEqual(r["unmapped"][1]["did_you_mean"], [])
        self.assertEqual(r["duplicate_keys"], {"Online": ["Digital", "Marketplace"]})
        self.assertEqual(r["unused_keys"], ["Catalogue", "Retail - South"])


class Reviews(unittest.TestCase):
    def test_one_rating_per_person_and_exceptions(self):
        db = sqlite3.connect(":memory:")
        db.executescript("""
            CREATE TABLE review_cycle (cycle_id, cycle_type, cycle_year);
            CREATE TABLE review_user (user_id, employee_id);
            CREATE TABLE review (reviewee_id, cycle_id, rating, is_calibrated);
            INSERT INTO review_cycle VALUES (1, 'annual', 2025), (2, 'midyear', 2025);
            INSERT INTO review_user VALUES ('u1', 'E1'), ('u2', 'E2'), ('u3', NULL), ('u4', 'E4');
            INSERT INTO review VALUES
              ('u1', 1, 5, 1), ('u1', 1, 2, 0), ('u1', 2, 1, 1),  -- one good rating, noise ignored
              ('u2', 1, 3, 1), ('u2', 1, 4, 1),                   -- two calibrated ratings
              ('u3', 1, 4, 1),                                    -- no HR link
              ('u4', 1, NULL, 1);                                 -- not rated yet
        """)
        sql = SKILLS / "review-rating-model/sql"
        self.assertEqual(db.execute((sql / "dim_review.sql").read_text()).fetchall(), [("E1", 2025, 5, 1)])
        got = {(r[0], r[1]) for r in db.execute((sql / "review_exceptions.sql").read_text())}
        self.assertEqual(got, {("more than one calibrated rating", "u2"), ("no link to the HR employee ID", "u3")})


class Privacy(unittest.TestCase):
    def run_suppress(self, counts):
        rows = [{"p": "A", "d": i, "n": n, "x": 1} for i, n in enumerate(counts)]
        out, totals = privacy_gate.suppress(rows, "p", "n", ["x"])
        return [r["n"] for r in out], totals, out

    def test_neighbour_is_hidden_too(self):
        counts, totals, out = self.run_suppress([40, 3, 12])
        self.assertEqual((counts, totals), ([40, None, None], set()))
        self.assertIsNone(out[1]["x"])

    def test_two_tiny_groups_still_reveal_a_tiny_total(self):
        self.assertEqual(self.run_suppress([40, 1, 2, 9])[0], [40, None, None, None])

    def test_total_is_hidden_when_no_neighbour_is_left(self):
        self.assertEqual(self.run_suppress([3])[1], {"A"})

    def test_nothing_hidden_when_groups_are_large(self):
        self.assertEqual(self.run_suppress([40, 5, 0])[0], [40, 5, 0])

    def test_columns_and_pseudonym(self):
        bad = privacy_gate.check_columns(["dept", "work_email", "survey_comment", "Employee_ID"])
        self.assertEqual(set(bad), {"work_email", "survey_comment", "Employee_ID"})
        key = b"k" * 32
        self.assertEqual(privacy_gate.pseudonym(7, key), privacy_gate.pseudonym("7", key))
        self.assertNotEqual(privacy_gate.pseudonym(7, key), privacy_gate.pseudonym(7, b"z" * 32))
        with self.assertRaises(ValueError):
            privacy_gate.pseudonym(7, b"short")


class Sheet(unittest.TestCase):
    def setUp(self):
        ex = SKILLS / "shared-sheet-validation/examples"
        self.rules = json.loads((ex / "rules.json").read_text())
        self.valid, self.bad = sheet_validator.validate(mapping_audit._read(ex / "sheet.csv"), self.rules)

    def test_valid_rows_are_standardised(self):
        self.assertEqual(self.valid, [{"customer": "Acorn Foods", "start_date": "2026-01-01",
                                       "end_date": "2026-12-31", "volume": 1200.0}])

    def test_every_problem_has_a_line_and_reason(self):
        reasons = {b["line"]: b["reasons"][0] for b in self.bad}
        self.assertEqual(sorted(reasons), [3, 4, 5, 7])
        self.assertIn("not a number", reasons[3])
        self.assertIn("same key as line 2", reasons[4])
        self.assertIn("is after", reasons[5])
        self.assertIn("not a known date", reasons[7])

    def test_missing_column_stops_the_load(self):
        with self.assertRaises(ValueError):
            sheet_validator.validate([{"client": "x"}], self.rules)

    def test_diff(self):
        old = [{"k": "a", "v": 1}, {"k": "b", "v": 1}]
        new = [{"k": "a", "v": 2}, {"k": "c", "v": 1}]
        self.assertEqual(sheet_validator.diff(old, new, ["k"]),
                         {"added": [("c",)], "removed": [("b",)], "changed": [("a",)]})


class Postal(unittest.TestCase):
    def test_checks(self):
        with open(SKILLS / "postal-address-lookup/examples/sample_postal.txt", encoding="utf-8") as f:
            look = PostalLookup(f)
        cases = [
            (("US", "lakeview", "na", "10001-1234"), "ok"),
            (("US", "Lakeview", "SA", "10002"), "ok"),
            (("US", "Saint Orrin", "NA", "501"), "ok"),
            (("CA", "Montclair-Est", "WA", "x1y 2z3"), "ok"),
            (("US", "Lakeview", "SA", "10001"), "postal code is in another state"),
            (("US", "Ft. Bell", "NA", "10001"), "city and postal code do not match"),
            (("US", "Nowhere", "NA", "10001"), "unknown city name for this state"),
            (("US", "Lakeview", "NA", "99999"), "unknown postal code"),
        ]
        for args, expected in cases:
            self.assertEqual(look.check(*args), expected, args)
        self.assertEqual(look.postals("US", "Lakeview", "NA"), ["10001", "10002"])


class Slack(unittest.TestCase):
    def setUp(self):
        rows = [{"account": "A&B <x>", "actual": 82, "target": 100}, {"account": "C", "actual": 5, "target": 0},
                {"account": "No channel", "actual": 1, "target": 1}]
        self.msgs, self.unrouted = slack_digest.build("March", rows, {"A&B <x>": "C1", "C": "C2"})
        self.posts, self.saved = [], []

    def send(self, **kw):
        return slack_digest.send(self.msgs, lambda c, t, b: self.posts.append(c), "TEST", mark_sent=self.saved.append, **kw)

    def test_build(self):
        self.assertEqual(self.unrouted, ["No channel"])
        self.assertIn("A&amp;B &lt;x&gt;", self.msgs[0]["text"])
        self.assertIn("82% of target", self.msgs[0]["text"])
        self.assertIn("no target set", self.msgs[1]["text"])

    def test_test_channel_is_the_default(self):
        self.send()
        self.assertEqual((self.posts, self.saved), (["TEST", "TEST"], []))

    def test_live_needs_a_matching_code_and_skips_sent(self):
        code = slack_digest.approval_code(self.msgs)
        self.assertEqual(self.send(approved=code, already_sent=["March|C"]), ["March|A&B <x>"])
        self.assertEqual(self.posts, ["C1"])
        self.msgs[0]["text"] += " edited"
        with self.assertRaises(ValueError):
            self.send(approved=code)

    def test_crash_keeps_what_was_sent(self):
        def post(channel, text, blocks):
            if channel == "C2":
                raise RuntimeError("network")
        with self.assertRaises(RuntimeError):
            slack_digest.send(self.msgs, post, "TEST", approved=slack_digest.approval_code(self.msgs),
                              mark_sent=self.saved.append)
        self.assertEqual(self.saved, ["March|A&B <x>"])


class RunLogging(unittest.TestCase):
    def setUp(self):
        self.clock, self.mails = datetime(2026, 3, 1, tzinfo=timezone.utc), []
        self.log = RunLog(lambda s, b: self.mails.append((s, b)), now=lambda: self.clock)

    def fail(self, message="Column x7 not found", job="load"):
        with self.assertRaises(ValueError):
            with self.log.run(job, "silver"):
                raise ValueError(message)

    def test_success_is_logged(self):
        with self.log.run("load", "silver"):
            pass
        self.assertEqual(self.log.db.execute("SELECT status FROM run_log").fetchall(), [("SUCCESS",)])

    def test_same_failure_is_quiet_then_alerts_again(self):
        self.fail()
        self.fail("Column x8 not found")
        self.assertEqual(len(self.mails), 1)
        self.fail("permission denied")
        self.assertEqual(len(self.mails), 2)
        self.clock += timedelta(hours=7)
        self.fail()
        self.assertEqual(len(self.mails), 3)

    def test_mail_failure_keeps_the_real_error(self):
        def broken(subject, body):
            raise OSError("smtp down")
        self.log.notify = broken
        self.fail()
        msg, notified = self.log.db.execute("SELECT message, notified FROM run_log").fetchone()
        self.assertIn("alert not sent", msg)
        self.assertEqual(notified, 0)

    def test_redact_and_classify(self):
        text = redact("password=abc123; postgres://bob:hunter2@host/db Authorization: Bearer eyJ.a-b token: zzz")
        for secret in ("abc123", "hunter2", "eyJ", "zzz"):
            self.assertNotIn(secret, text)
        self.assertEqual(classify("HTTP 429"), "rate limit")
        self.assertEqual(classify("something odd"), "other")
        self.assertNotEqual(fingerprint("a", "x"), fingerprint("b", "x"))


class Board(unittest.TestCase):
    def test_example(self):
        items = mapping_audit._read(SKILLS / "board-audit/examples/board.csv")
        got = set(board_audit.audit(items, date(2026, 3, 16)))
        self.assertEqual(got, {
            ("DEMO-1", "done but still has open items: DEMO-3"),
            ("DEMO-3", "assignee differs from the parent story"),
            ("DEMO-3", "overdue since 2026-03-12"),
            ("DEMO-6", "sub-task has no parent story"),
            ("DEMO-6", "done but has no actual end date"),
            ("DEMO-6", "done but has no time logged"),
            ("Person B", "16 open points, over the limit of 13"),
        })


if __name__ == "__main__":
    unittest.main()
