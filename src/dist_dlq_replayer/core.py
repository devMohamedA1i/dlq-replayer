"""Dead-letter queue inspection, classification, and replay."""

from __future__ import annotations

import time

PERMANENT_HINTS = (
    "validation",
    "schema",
    "malformed",
    "not found",
    "invalid",
    "deserialize",
    "constraint",
)
TRANSIENT_HINTS = (
    "timeout",
    "timed out",
    "connection",
    "503",
    "502",
    "temporarily",
    "unavailable",
    "rate limit",
    "429",
)


def classify(message):
    error = str(message.get("error", "")).lower()
    if any(hint in error for hint in PERMANENT_HINTS):
        return "poison-pill"
    if any(hint in error for hint in TRANSIENT_HINTS):
        return "transient"
    if int(message.get("attempts", 0) or 0) >= 5:
        return "poison-pill"
    return "transient"


def inspect_dlq(messages):
    classified = [{"message": m, "classification": classify(m)} for m in messages or []]
    by_error = {}
    for entry in classified:
        error = str(entry["message"].get("error", "unknown"))
        by_error[error] = by_error.get(error, 0) + 1
    return {
        "total": len(classified),
        "poison_pills": [e["message"] for e in classified if e["classification"] == "poison-pill"],
        "transient": [e["message"] for e in classified if e["classification"] == "transient"],
        "by_error": by_error,
        "classified": classified,
    }


def replay(messages, handler, batch_size=10, delay_seconds=0.0, sleeper=time.sleep, max_attempts=3):
    report = inspect_dlq(messages)
    replayed, requeued, dead = [], [], list(report["poison_pills"])
    pending = list(report["transient"])
    attempts = 0
    while pending:
        batch = pending[:batch_size]
        pending = pending[batch_size:]
        for message in batch:
            attempts += 1
            try:
                if handler(message):
                    replayed.append(message)
                else:
                    raise RuntimeError("handler rejected message")
            except Exception:
                retry = dict(message)
                retry["attempts"] = int(message.get("attempts", 0) or 0) + 1
                if retry["attempts"] >= max_attempts:
                    dead.append(retry)
                else:
                    requeued.append(retry)
            if delay_seconds:
                sleeper(delay_seconds)
    return {
        "replayed": replayed,
        "requeued": requeued,
        "dead_letter": dead,
        "handler_calls": attempts,
        "poison_skipped": len(report["poison_pills"]),
    }
