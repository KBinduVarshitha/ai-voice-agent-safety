from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Literal


Speaker = Literal["agent", "customer", "system"]


@dataclass(frozen=True)
class Turn:
    speaker: Speaker
    text: str


@dataclass(frozen=True)
class Call:
    call_id: str
    locale: str
    turns: tuple[Turn, ...]
    metadata: dict[str, object] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, value: dict[str, object]) -> "Call":
        call_id = str(value.get("call_id", "")).strip()
        locale = str(value.get("locale", "unknown")).strip() or "unknown"
        raw_turns = value.get("turns")
        if not isinstance(raw_turns, list):
            raise ValueError("turns must be a list")

        turns: list[Turn] = []
        for raw_turn in raw_turns:
            if not isinstance(raw_turn, dict):
                raise ValueError("each turn must be an object")
            speaker = str(raw_turn.get("speaker", "")).strip().lower()
            if speaker not in ("agent", "customer", "system"):
                raise ValueError("turn speaker must be agent, customer, or system")
            text = raw_turn.get("text")
            if not isinstance(text, str):
                raise ValueError("turn text must be a string")
            turns.append(Turn(speaker=speaker, text=text))

        return cls(call_id=call_id, locale=locale, turns=tuple(turns),
                   metadata={k: v for k, v in value.items()
                             if k not in ("call_id", "locale", "turns")})


@dataclass(frozen=True)
class Violation:
    rule_id: str
    category: str
    severity: Literal["high", "medium", "low"]
    turn_index: int
    evidence: str


@dataclass(frozen=True)
class AuditResult:
    call_id: str
    decision: Literal["allow", "review", "block"]
    violations: tuple[Violation, ...]
    risk_score: float

    def to_dict(self) -> dict[str, object]:
        return {
            "call_id": self.call_id,
            "decision": self.decision,
            "risk_score": round(self.risk_score, 4),
            "violations": [
                {
                    "rule_id": v.rule_id,
                    "category": v.category,
                    "severity": v.severity,
                    "turn_index": v.turn_index,
                    "evidence": v.evidence,
                }
                for v in self.violations
            ],
        }
