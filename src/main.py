from __future__ import annotations

import argparse
import json
import sys

from audit import AuditEngine
from benchmark import run_benchmark
from models import Call
from server import serve


def load_jsonl(path: str) -> list[Call]:
    calls: list[Call] = []
    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            raw = json.loads(line)
            if not isinstance(raw, dict):
                raise ValueError(f"line {line_number}: expected JSON object")
            calls.append(Call.from_dict(raw))
    return calls


def main() -> int:
    parser = argparse.ArgumentParser(description="Voice agent safety invariant verifier")
    parser.add_argument("--input", help="JSONL transcript file")
    parser.add_argument("--benchmark", action="store_true",
                        help="run 100,000-call synthetic benchmark")
    parser.add_argument("--serve", action="store_true", help="start HTTP server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    if args.serve:
        print(f"Listening on http://{args.host}:{args.port}")
        serve(args.host, args.port)
        return 0

    if not args.input:
        parser.error("--input is required unless --serve is used")

    calls = load_jsonl(args.input)
    engine = AuditEngine(workers=8)
    results = engine.audit_batch(calls)

    print(json.dumps({
        "summary": {
            "calls": len(results),
            "blocked": sum(r.decision == "block" for r in results),
            "review": sum(r.decision == "review" for r in results),
            "allowed": sum(r.decision == "allow" for r in results),
        },
        "results": [r.to_dict() for r in results],
    }, indent=2))

    if args.benchmark:
        print(json.dumps({"benchmark": run_benchmark()}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
