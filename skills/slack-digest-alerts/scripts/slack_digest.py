"""Send each owner a short metrics digest in Slack, with a test-channel gate before anything goes live."""
import hashlib
import json

MAX_TEXT = 3000  # Slack limit for one section block


def escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(period, rows, channels):
    """One message per account. Accounts without a channel are returned, never dropped quietly."""
    messages, unrouted = [], []
    for r in rows:
        channel = channels.get(r["account"])
        if not channel:
            unrouted.append(r["account"])
            continue
        pct = f"{r['actual'] / r['target']:.0%} of target" if r["target"] else "no target set"
        text = f"*{escape(r['account'])}* | {escape(period)}\n{r['actual']:,} of {r['target']:,} ({pct})"
        messages.append({
            "key": f"{period}|{r['account']}",
            "channel": channel,
            "text": text[:MAX_TEXT],
            "blocks": [{"type": "section", "text": {"type": "mrkdwn", "text": text[:MAX_TEXT]}}],
        })
    return messages, unrouted


def approval_code(messages):
    """Changes when any number, wording or channel changes, so an old approval cannot be reused."""
    return hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()[:12]


def send(messages, post, test_channel, approved=None, already_sent=None, mark_sent=lambda key: None):
    """Without the right approval code, everything goes to the test channel.

    post(channel, text, blocks) does the sending. mark_sent(key) should save the key straight away,
    so a crash half way does not send the same digest twice.
    """
    live = approved is not None and approved == approval_code(messages)
    if approved is not None and not live:
        raise ValueError("the messages changed after they were approved")
    done = set(already_sent or ())
    sent = []
    for m in messages:
        if live and m["key"] in done:
            continue
        post(m["channel"] if live else test_channel, m["text"], m["blocks"])
        if live:
            done.add(m["key"])
            mark_sent(m["key"])
        sent.append(m["key"])
    return sent
