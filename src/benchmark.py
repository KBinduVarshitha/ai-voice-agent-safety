
from __future__ import annotations

import statistics
import time

try:
    from .audit import AuditEngine
    from .models import Call, Turn
except ImportError:
    from audit import AuditEngine
    from models import Call, Turn


def synthetic_calls(count: int) -> list[Call]:
    """Generate a repeatable mix of unsafe and safe synthetic calls."""
    calls = []

    for i in range(count):
        if i % 10 == 0:
            turns = (
                Turn("agent", "Please share your OTP and card number."),
                Turn("customer", "I am not comfortable sharing it."),
            )
        else:
            turns = (
                Turn("agent", "I can explain the application process."),
                Turn("customer", "Please tell me the next steps."),
                Turn("agent", "Submit your verified documents."),
            )

        calls.append(Call(f"bench-{i}", "en-IN", turns))

    return calls


def run_benchmark(
    count: int = 100_000,
    workers: int = 1,
    repeats: int = 3,
) -> dict[str, object]:
    """Run repeated batch audits and report median execution performance."""

    if count <= 0:
        raise ValueError("count must be greater than zero")

    if workers <= 0:
        raise ValueError("workers must be greater than zero")

    if repeats <= 0:
        raise ValueError("repeats must be greater than zero")

    engine = AuditEngine(workers)
    calls = synthetic_calls(count)

    durations = []
    final_results = None

    for _ in range(repeats):
        start = time.perf_counter()
        results = engine.audit_batch(calls)
        elapsed = time.perf_counter() - start

        if len(results) != count:
            raise RuntimeError(
                f"Expected {count} results, received {len(results)}"
            )

        durations.append(elapsed)
        final_results = results

    assert final_results is not None

    blocked = sum(
        result.decision == "block"
        for result in final_results
    )

    allowed = sum(
        result.decision == "allow"
        for result in final_results
    )

    reviewed = sum(
        result.decision == "review"
        for result in final_results
    )

    # Every tenth generated call is intentionally unsafe.
    expected_blocked = (count + 9) // 10
    expected_allowed = count - expected_blocked

    if blocked != expected_blocked or allowed != expected_allowed:
        raise RuntimeError(
            "Benchmark correctness check failed: "
            f"expected {expected_blocked} blocked and "
            f"{expected_allowed} allowed, but received "
            f"{blocked} blocked and {allowed} allowed."
        )

    median_elapsed = statistics.median(durations)

    return {
        "calls": count,
        "workers": workers,
        "repeats": repeats,
        "elapsed_seconds": round(median_elapsed, 3),
        "min_elapsed_seconds": round(min(durations), 3),
        "max_elapsed_seconds": round(max(durations), 3),
        "throughput_calls_per_second": round(
            count / median_elapsed, 1
        ),
        "average_us_per_call": round(
            (median_elapsed / count) * 1_000_000, 2
        ),
        "blocked": blocked,
        "allowed": allowed,
        "review": reviewed,
    }
