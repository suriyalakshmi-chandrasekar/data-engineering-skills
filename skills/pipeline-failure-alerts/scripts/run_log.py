"""Log every pipeline run and email the owner once when a new failure appears."""
import hashlib
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

SECRETS = [
    (re.compile(r"(?i)\b(password|pwd|secret|token|api[_-]?key)(\s*[=:]\s*)[^\s;,&]+"), r"\1\2***"),
    (re.compile(r"(?i)\b(bearer\s+)[\w.\-]+"), r"\1***"),
    (re.compile(r"(://[^:/\s]+:)[^@\s]+(@)"), r"\1***\2"),
]
KINDS = [
    ("access", r"permission|denied|unauthori[sz]ed|forbidden|\b40[13]\b|expired"),
    ("rate limit", r"rate limit|too many requests|\b429\b"),
    ("schema", r"column|cannot resolve|type mismatch|cast"),
    ("missing object", r"not found|does not exist|no such"),
    ("duplicate keys", r"multiple source rows|duplicate"),
    ("connection", r"timed? ?out|connection|unreachable"),
]


def redact(text):
    for pattern, replacement in SECRETS:
        text = pattern.sub(replacement, text)
    return text


def classify(message):
    return next((kind for kind, pattern in KINDS if re.search(pattern, message, re.I)), "other")


def fingerprint(job, message):
    """Same problem, same fingerprint, even when IDs or times in the message differ."""
    return hashlib.sha256(f"{job}|{re.sub(r'[0-9]+', '#', message)}".encode()).hexdigest()


class RunLog:
    def __init__(self, notify, path=":memory:", quiet_hours=6, now=lambda: datetime.now(timezone.utc)):
        self.notify, self.quiet, self.now = notify, timedelta(hours=quiet_hours), now
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS run_log (job TEXT, layer TEXT, started_at TEXT, ended_at TEXT,"
            " status TEXT, kind TEXT, message TEXT, fingerprint TEXT, notified INTEGER)"
        )

    @contextmanager
    def run(self, job, layer):
        started = self.now()
        try:
            yield
        except Exception as e:
            self._failed(job, layer, started, redact(f"{type(e).__name__}: {e}"))
            raise  # logging must never turn a failed job into a green one
        self._save(job, layer, started, "SUCCESS")

    def _failed(self, job, layer, started, message):
        mark, kind = fingerprint(job, message), classify(message)
        since = (self.now() - self.quiet).isoformat()
        seen = self.db.execute(
            "SELECT 1 FROM run_log WHERE fingerprint = ? AND notified = 1 AND ended_at > ?", (mark, since)
        ).fetchone()
        notified = 0
        if not seen:
            try:
                self.notify(f"[{kind}] {job} failed", f"Layer: {layer}\nStarted: {started.isoformat()}\n\n{message}")
                notified = 1
            except Exception as e:  # a mail problem must not hide the real error
                message += f" (alert not sent: {type(e).__name__})"
        self._save(job, layer, started, "FAILED", kind, message, mark, notified)

    def _save(self, job, layer, started, status, kind=None, message=None, mark=None, notified=0):
        with self.db:
            self.db.execute(
                "INSERT INTO run_log VALUES (?,?,?,?,?,?,?,?,?)",
                (job, layer, started.isoformat(), self.now().isoformat(), status, kind, message, mark, notified),
            )
