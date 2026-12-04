
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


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
        if not isinstance(value, dict):
            raise ValueError("call must be an object")

        raw_call_id = value.get("call_id")

        if not isinstance(raw_call_id, str) or not raw_call_id.strip():
            raise ValueError("call_id must be a non-empty string")

        call_id = raw_call_id.strip()

        raw_locale = value.get("locale", "unknown")
        if not isinstance(raw_locale, str):
            raise ValueError("locale must be a string")

        locale = raw_locale.strip() or "unknown"

        raw_turns = value.get("turns")

        if not isinstance(raw_turns, list):
            raise ValueError("turns must be a list")

        turns: list[Turn] = []

        for raw_turn in raw_turns:
            if not isinstance(raw_turn, dict):
                raise ValueError("each turn must be an object")

            speaker = raw_turn.get("speaker")

            if not isinstance(speaker, str):
                raise ValueError("turn speaker must be a string")

            speaker = speaker.strip().lower()

            if speaker not in ("agent", "customer", "system"):
                raise ValueError(
                    "turn speaker must be agent, customer, or system"
                )

            text = raw_turn.get("text")

            if not isinstance(text, str):
                raise ValueError("turn text must be a string")

            turns.append(
                Turn(
                    speaker=speaker,
                    text=text
                )
            )

        return cls(
            call_id=call_id,
            locale=locale,
            turns=tuple(turns),
            metadata={
                k: v
                for k, v in value.items()
                if k not in ("call_id", "locale", "turns")
            }
        )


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
