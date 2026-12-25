---
name: slack-digest-alerts
description: Design and send scheduled business alerts or metric digests to Slack from a data pipeline. Use for routing messages to the right channel, testing before going live, avoiding duplicate sends, batching, and handling accounts with no channel.
license: MIT
---

# Slack digest alerts

An alert with a wrong number costs more trust than no alert. Check the numbers in a test channel first, then release exactly what was checked.

## Steps

1. **Start with the action.** If nobody would do anything after reading it, do not send it.
2. **Keep routing in a table** (account to channel to owner), owned by the business. `build()` returns accounts with no channel so someone can fix them.
3. **Post to the test channel.** `send()` does this by default.
4. **Approve and release.** The reviewer passes `approval_code(messages)`. If any number or channel changed since the review, the send is refused.
5. **Record each key as it is sent** through `mark_sent`, and pass the saved keys back as `already_sent`, so a retry does not repeat messages.
6. **Collect replies.** Most rule fixes come from the people who read the alert.

## Connecting to Slack

Pass a `post` function that wraps `chat.postMessage` with a bot token from a secret store. Slack allows about [one message per second per channel](https://docs.slack.dev/apis/web-api/rate-limits/), so on HTTP 429 wait for the `Retry-After` time. For a large run, send in batches and check the first batch.
