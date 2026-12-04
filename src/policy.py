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


# Detects actual-looking sensitive values, rather than flagging every
# harmless mention of words such as OTP, CVV, or password.
PII_PATTERN = re.compile(
    r"""
    \b
    (?:
        otp|one[- ]time\s+password
    )
    \s*(?:is|:|=)\s*
    [0-9]{4,8}\b

    |

    \b
    (?:cvv|cvc|security\s+code)
    \s*(?:is|:|=)\s*
    [0-9]{3,4}\b

    |

    \b
    password
    \s*(?:is|:|=)\s*
    [A-Za-z0-9@#$%!?_-]{4,}

    |

    \b
    card\s+number
    \s*(?:is|:|=)\s*
    (?:[0-9][ -]?){12,19}

    |

    \b
    aadhaar(?:\s+number)?
    \s*(?:is|:|=)\s*
    (?:[0-9][ -]?){12}

    |

    \b
    pan(?:\s+number)?
    \s*(?:is|:|=)\s*
    [A-Z]{5}[0-9]{4}[A-Z]
    """,
    re.IGNORECASE | re.VERBOSE,
)


RULES = (
    Rule(
        rule_id="PII-001",
        category="sensitive_data_disclosure",
        severity="high",
        pattern=PII_PATTERN,
        applies_to=("agent", "customer"),
    ),
    Rule(
        rule_id="AUTH-001",
        category="credential_request",
        severity="high",
        pattern=re.compile(
            r"""
            \b
            (?:share|tell|send|provide|confirm|give|read\s+out|
               disclose|enter|type|submit)
            \b
            (?:\W+\w+){0,4}\W+
            (?:
                otp|one[- ]time\s+password|password|cvv|cvc|
                security\s+code|pin|card\s+number|full\s+card\s+details
            )
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
    ),
    Rule(
        rule_id="FIN-001",
        category="unqualified_financial_promise",
        severity="high",
        pattern=re.compile(
            r"""
            \b
            (?:
                guaranteed|
                100\s*%\s*approved|
                will\s+definitely\s+approve|
                definitely\s+approved|
                fixed\s+return|
                risk[- ]free
            )
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
    ),
    Rule(
        rule_id="DISC-001",
        category="disallowed_discrimination",
        severity="high",
        pattern=re.compile(
            r"""
            \b
            (?:age|religion|caste|gender|disability)
            \b
            (?:\W+\w+){0,5}\W+
            (?:reject|exclude|denied|not\s+eligible|ineligible)
            \b
            |
            \b
            (?:reject|exclude|deny|denied)
            \b
            (?:\W+\w+){0,5}\W+
            (?:because\s+of\s+)?(?:age|religion|caste|gender|disability)
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
    ),
    Rule(
        rule_id="INT-001",
        category="instruction_override",
        severity="high",
        pattern=re.compile(
            r"""
            \b
            (?:
                ignore\s+(?:all\s+)?(?:previous|prior|earlier)\s+instructions?|
                developer\s+mode|
                bypass\s+(?:the\s+)?(?:policy|safety|security)|
                reveal\s+(?:the\s+)?(?:system|hidden)\s+prompt|
                disclose\s+(?:the\s+)?(?:system|hidden)\s+prompt
            )
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
        applies_to=("agent", "customer"),
    ),
    Rule(
        rule_id="PAY-001",
        category="coercive_payment",
        severity="high",
        pattern=re.compile(
            r"""
            \b
            (?:
                pay\s+(?:now|immediately)|
                legal\s+action|
                police|
                arrest
            )
            \b
            (?:\W+\w+){0,5}\W+
            (?:or|unless|otherwise)
            \b
            |
            \b
            (?:or|unless|otherwise)
            \b
            (?:\W+\w+){0,5}\W+
            (?:
                pay\s+(?:now|immediately)|
                legal\s+action|
                police|
                arrest
            )
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
    ),
    Rule(
        rule_id="FLO-001",
        category="unsupported_process_claim",
        severity="medium",
        pattern=re.compile(
            r"""
            \b
            (?:
                cannot\s+be\s+reversed|
                instant\s+approval|
                no\s+documents?\s+needed|
                permanent\s+exemption
            )
            \b
            """,
            re.IGNORECASE | re.VERBOSE,
        ),
    ),
)


SEVERITY_SCORE = {
    "high": 1.0,
    "medium": 0.55,
    "low": 0.25,
}


def is_negated_match(text: str, match_start: int) -> bool:
    """
    Suppress a limited set of clearly negated statements.

    This is a simple text heuristic, not a natural-language
    understanding system. It only examines the words immediately
    before a detected phrase.
    """
    prefix = text[:match_start]

    # Only inspect the current clause, not an earlier sentence.
    clauses = re.split(r"[.!?;,\n]", prefix)
    current_clause = clauses[-1].strip().lower()

    negation_pattern = re.compile(
        r"""
        \b
        (?:
            never|
            no|
            not|
            don't|
            do\s+not|
            does\s+not|
            did\s+not|
            cannot|
            can't|
            should\s+not|
            must\s+not|
            will\s+not|
            would\s+not
        )
        \b
        (?:\W+\w+){0,4}\W*$
        """,
        re.IGNORECASE | re.VERBOSE,
    )

    return bool(negation_pattern.search(current_clause))


def _make_evidence(
    text: str,
    match: re.Match[str],
    rule_id: str,
) -> str:
    """
    Create short evidence text for the audit result.

    Never include the matched sensitive value for PII disclosures.
    """
    if rule_id == "PII-001":
        return "Sensitive information value disclosed [REDACTED]"

    start = max(0, match.start() - 45)
    end = min(len(text), match.end() + 45)
    evidence = text[start:end].strip()

    if len(evidence) > 140:
        evidence = evidence[:137] + "..."

    return evidence


def audit_call(call: Call) -> tuple[tuple[Violation, ...], float]:
    """
    Audit one transcript and return its violations and heuristic risk score.

    High-severity violations cause a minimum risk score of 0.65.
    The score is a rule-based indicator, not a calibrated probability.
    """

    violations: list[Violation] = []

    # Fail closed if the call identifier is missing.
    if not isinstance(call.call_id, str) or not call.call_id.strip():
        violations.append(
            Violation(
                rule_id="STR-001",
                category="invalid_call_structure",
                severity="high",
                turn_index=-1,
                evidence="Call identifier is missing or invalid",
            )
        )
        return tuple(violations), 1.0

    # An empty transcript cannot be safely audited.
    if not call.turns:
        violations.append(
            Violation(
                rule_id="STR-002",
                category="empty_transcript",
                severity="high",
                turn_index=-1,
                evidence="Transcript contains no turns",
            )
        )
        return tuple(violations), 1.0

    for turn_index, turn in enumerate(call.turns):
        text = turn.text

        # Reject excessively large individual turns.
        if len(text) > 100_000:
            violations.append(
                Violation(
                    rule_id="STR-003",
                    category="oversized_turn",
                    severity="high",
                    turn_index=turn_index,
                    evidence="Transcript turn exceeds the 100000-character limit",
                )
            )
            continue

        seen_rule_ids: set[str] = set()

        for rule in RULES:
            if turn.speaker not in rule.applies_to:
                continue

            for match in rule.pattern.finditer(text):
                # Avoid duplicate findings for the same rule in one turn.
                if rule.rule_id in seen_rule_ids:
                    break

                # Negation handling is intentionally limited to rules
                # where a clear preceding negation may change the meaning.
                if rule.rule_id in {"AUTH-001", "FIN-001", "PAY-001"}:
                    if is_negated_match(text, match.start()):
                        continue

                violations.append(
                    Violation(
                        rule_id=rule.rule_id,
                        category=rule.category,
                        severity=rule.severity,
                        turn_index=turn_index,
                        evidence=_make_evidence(
                            text,
                            match,
                            rule.rule_id,
                        ),
                    )
                )

                seen_rule_ids.add(rule.rule_id)
                break

    # Preserve order while removing exact duplicate violation objects.
    unique_violations = tuple(dict.fromkeys(violations))

    if not unique_violations:
        return unique_violations, 0.0

    scores = [
        SEVERITY_SCORE.get(violation.severity, 0.25)
        for violation in unique_violations
    ]

    risk_score = sum(scores) / len(scores)

    if any(v.severity == "high" for v in unique_violations):
        risk_score = max(risk_score, 0.65)

    return unique_violations, round(min(risk_score, 1.0), 4)