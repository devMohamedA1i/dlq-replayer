# dist-dlq-replayer

Dead-letter queue inspector that classifies poison pills versus transient failures and replays recoverable messages in rate-limited batches. A Python package for distributed systems, queues, and resilience that runs locally, with a test suite designed to pass completely offline.

## Problem

DLQs mix permanent poison (bad schema) with transient failures (timeouts). Replaying everything blindly re-poisons consumers; this tool separates them by error class and attempt count.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Inspect a DLQ file:

```bash
dist-dlq-replayer dlq.jsonl --inspect-only --format json
```

3. Replay transient messages with an always-OK demo handler:

```bash
dist-dlq-replayer dlq.jsonl --batch-size 5 --delay-seconds 0.1
```

## Architecture

Classification: validation/schema/deserialize errors are poison; timeout/connection/5xx/429 are transient; 5+ attempts escalates to poison. Replay processes transient messages in batches with optional delay, requeues failures below max attempts, and parks the rest dead.

## Usage

```python
from dist_dlq_replayer import replay

result = replay(messages, handler=process, batch_size=10)
print(len(result["replayed"]))
```

CLI flags: positional `dlq` (or `-`), `--inspect-only`, `--batch-size`, `--delay-seconds`, and `--format {text,json}`.

## License

Apache-2.0. See [LICENSE](LICENSE).
