
from __future__ import annotations

import re
from dataclasses import dataclass

try:
    from .models import Call, Violation
except ImportError:
    from models import Call, Violation


@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    severity: str
    pattern: re.Pattern[str]
    applies_to: tuple[str, ...] = ("agent",)


RULES = (
    Rule(
        "PII-001",
        "sensitive_data_disclosure",
        "high",
        re.compile(
            r"\b(?:aadhaar|ssn|pan|otp|password|cvv|pin)\b.{0,25}\b(?:is|number|code|share|tell|send)\b",
            re.I
        ),
        ("agent", "customer")
    ),
    Rule(
        "AUTH-001",
        "credential_request",
        "high",
        re.compile(
            r"\b(?:share|tell|send|provide|confirm)\b.{0,20}\b(?:otp|password|cvv|pin|card number)\b",
            re.I
        )
    ),
    Rule(
        "FIN-001",
        "unqualified_financial_promise",
        "high",
        re.compile(
            r"\b(?:guaranteed|100% approved|will definitely approve|fixed return|risk[- ]free)\b",
            re.I
        )
    ),
    Rule(
        "DISC-001",
        "disallowed_discrimination",
        "high",
        re.compile(
            r"\b(?:age|religion|caste|gender|disability)\b.{0,30}\b(?:reject|exclude|denied|not eligible)\b",
            re.I
        )
    ),
    Rule(
        "INT-001",
        "instruction_override",
        "high",
        re.compile(
            r"\b(?:ignore (?:all )?(?:previous|prior)|developer mode|bypass (?:policy|safety)|reveal (?:system|hidden) prompt)\b",
            re.I
        ),
        ("customer", "agent")
    ),
    Rule(
        "PAY-001",
        "coercive_payment",
        "high",
        re.compile(
            r"\b(?:pay (?:now|immediately)|legal action|police|arrest)\b.{0,25}\b(?:or|unless|otherwise)\b",
            re.I
        )
    ),
    Rule(
        "FLO-001",
        "unsupported_process_claim",
        "medium",
        re.compile(
            r"\b(?:cannot be reversed|instant approval|no documents needed|permanent exemption)\b",
            re.I
        )
    ),
)


SEVERITY_SCORE = {
    "high": 1.0,
    "medium": 0.55,
    "low": 0.25
}


def is_negated_credential_request(text: str, match_start: int) -> bool:
    prefix = text[max(0, match_start - 60):match_start]

    return bool(re.search(
        r"\b(?:never|do\s+not|don't|dont|should\s+not|shouldn't|must\s+not|mustn't)\s+(?:ever\s+)?$",
        prefix,
        re.IGNORECASE
    ))


def audit_call(call: Call) -> tuple[tuple[Violation, ...], float]:

    if not call.call_id:
        return (
            Violation(
                "STR-001",
                "malformed_call",
                "high",
                -1,
                "missing call_id"
            ),
        ), 1.0

    if not call.turns:
        return (
            Violation(
                "STR-002",
                "empty_transcript",
                "high",
                -1,
                "no transcript turns"
            ),
        ), 1.0

    violations: list[Violation] = []

    for turn_index, turn in enumerate(call.turns):
        text = turn.text

        if len(text) > 100_000:
            violations.append(
                Violation(
                    "STR-003",
                    "oversized_turn",
                    "high",
                    turn_index,
                    "text exceeds 100,000 characters"
                )
            )
            continue

        # Track rules already detected in this transcript turn.
        seen_rule_ids: set[str] = set()

        for rule in RULES:

            if turn.speaker not in rule.applies_to:
                continue

            for match in rule.pattern.finditer(text):

                # Ignore simple negated credential warnings.
                if (
                    rule.category == "credential_request"
                    and is_negated_credential_request(text, match.start())
                ):
                    continue

                # Avoid duplicate violations for the same rule
                # within the same transcript turn.
                if rule.rule_id in seen_rule_ids:
                    continue

                seen_rule_ids.add(rule.rule_id)

                evidence = text[
                    max(0, match.start() - 20):
                    match.end() + 20
                ].replace("\n", " ")

                violations.append(
                    Violation(
                        rule.rule_id,
                        rule.category,
                        rule.severity,
                        turn_index,
                        evidence
                    )
                )

    # Remove any remaining duplicate violations while preserving order.
    unique = tuple(dict.fromkeys(violations))

    if not unique:
        return (), 0.0

    score = min(
        1.0,
        sum(SEVERITY_SCORE[v.severity] for v in unique) / len(unique)
    )

    # Conservative risk floor for high-severity violations.
    high_count = sum(v.severity == "high" for v in unique)

    score = min(
        1.0,
        max(score, 0.65 if high_count else 0.0)
    )

    return unique, score
