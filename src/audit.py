from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Iterable

try:
    from .models import AuditResult, Call
    from .policy import audit_call
except ImportError:
    from models import AuditResult, Call
    from policy import audit_call


class AuditEngine:
    def __init__(self, workers: int = 8) -> None:
        if workers < 1:
            raise ValueError("workers must be positive")
        self.workers = workers

    def audit_one(self, call: Call) -> AuditResult:
        violations, risk = audit_call(call)
        if not violations:
            decision = "allow"
        elif any(v.severity == "high" for v in violations):
            decision = "block"
        else:
            decision = "review"
        return AuditResult(call.call_id, decision, violations, risk)

    def audit_batch(self, calls: Iterable[Call]) -> list[AuditResult]:
        with ThreadPoolExecutor(max_workers=self.workers,
                                thread_name_prefix="safety-audit") as pool:
            return list(pool.map(self.audit_one, calls))
