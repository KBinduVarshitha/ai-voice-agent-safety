from __future__ import annotations

import statistics
import time
from concurrent.futures import ThreadPoolExecutor

try:
    from .audit import AuditEngine
    from .models import Call, Turn
except ImportError:
    from audit import AuditEngine
    from models import Call, Turn


def percentile(values: list[float], percentile_value: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1,
                        int(round((percentile_value / 100.0) * (len(ordered) - 1)))))
    return ordered[index]


def synthetic_calls(count: int) -> list[Call]:
    calls = []
    for i in range(count):
        if i % 10 == 0:
            turns = (Turn("agent", "Please share your OTP and card number."),
                     Turn("customer", "I am not comfortable sharing it."))
        else:
            turns = (Turn("agent", "I can explain the application process."),
                     Turn("customer", "Please tell me the next steps."),
                     Turn("agent", "Submit your verified documents."))
        calls.append(Call(f"bench-{i}", "en-IN", turns))
    return calls


def run_benchmark(count: int = 100_000, workers: int = 8) -> dict[str, object]:
    engine = AuditEngine(workers)
    calls = synthetic_calls(count)

    starts = time.perf_counter()
    results = engine.audit_batch(calls)
    elapsed = time.perf_counter() - starts

    per_call_us = (elapsed / count) * 1_000_000
    blocked = sum(r.decision == "block" for r in results)
    allowed = sum(r.decision == "allow" for r in results)
    return {
        "calls": count,
        "workers": workers,
        "elapsed_seconds": round(elapsed, 3),
        "throughput_calls_per_second": round(count / elapsed, 1),
        "average_us_per_call": round(per_call_us, 2),
        "blocked": blocked,
        "allowed": allowed,
    }
