"""CLI for dist-dlq-replayer."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import inspect_dlq, replay


def build_parser():
    p = argparse.ArgumentParser(
        prog="dist-dlq-replayer", description="Inspect and replay a dead-letter queue file."
    )
    p.add_argument("dlq", nargs="?", default="-", type=Path)
    p.add_argument("--inspect-only", action="store_true")
    p.add_argument("--batch-size", type=int, default=10)
    p.add_argument("--delay-seconds", type=float, default=0.0)
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        text = sys.stdin.read() if str(args.dlq) == "-" else args.dlq.read_text(encoding="utf-8")
        messages = [json.loads(line) for line in text.splitlines() if line.strip()]
        if args.inspect_only:
            report = inspect_dlq(messages)
            if args.format == "json":
                print(json.dumps(report, indent=2, default=str))
            else:
                print(
                    f"total={report['total']} poison={len(report['poison_pills'])} "
                    f"transient={len(report['transient'])}"
                )
            return 0
        result = replay(
            messages,
            handler=lambda m: True,
            batch_size=args.batch_size,
            delay_seconds=args.delay_seconds,
        )
        summary = {k: (len(v) if isinstance(v, list) else v) for k, v in result.items()}
        print(
            json.dumps(summary, indent=2)
            if args.format == "json"
            else f"replayed={len(result['replayed'])} dead={len(result['dead_letter'])}"
        )
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
