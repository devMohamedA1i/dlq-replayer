import json

from dist_dlq_replayer import classify, inspect_dlq, replay
from dist_dlq_replayer.cli import main

MESSAGES = [
    {"id": "1", "error": "validation: missing field", "attempts": 1},
    {"id": "2", "error": "connection timeout", "attempts": 1},
    {"id": "3", "error": "503 upstream unavailable", "attempts": 2},
    {"id": "4", "error": "schema mismatch", "attempts": 6},
]


def test_classification():
    assert classify(MESSAGES[0]) == "poison-pill"
    assert classify(MESSAGES[1]) == "transient"
    report = inspect_dlq(MESSAGES)
    assert len(report["poison_pills"]) == 2
    assert len(report["transient"]) == 2


def test_replay_skips_poison_and_retries():
    calls = []

    def handler(message):
        calls.append(message["id"])
        return message["id"] != "3"

    result = replay(MESSAGES, handler=lambda m: handler(m), max_attempts=3)
    assert [m["id"] for m in result["replayed"]] == ["2"]
    assert [m["id"] for m in result["requeued"]] == []
    assert {m["id"] for m in result["dead_letter"]} == {"1", "3", "4"}
    assert "1" not in calls and "4" not in calls


def test_cli(tmp_path, capsys):
    dlq = tmp_path / "dlq.jsonl"
    dlq.write_text("\n".join(json.dumps(m) for m in MESSAGES))
    assert main([str(dlq), "--inspect-only", "--format", "json"]) == 0
    assert '"total": 4' in capsys.readouterr().out
