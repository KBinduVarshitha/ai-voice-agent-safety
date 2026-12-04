# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Bindu Varshitha Karapakula
**Institution & Roll Identifier:** VIT AP | 23BCE9647
**GitHub Repository:** https://github.com/KBinduVarshitha/ai-voice-agent-safety
**Target Commit Hash:** UPDATE_AFTER_FINAL_COMMIT

## 1. Problem Definition

An autonomous voice agent handles approximately 100,000 calls per day. Unsafe, non-compliant, malformed, or adversarial interactions must be detected before decisions are operationalized. The system must provide reproducible and auditable results. Missing or invalid data must never be treated as evidence of safety.

## 2. Solution Approach and Use Case

VoxGuard is a deterministic, transcript-based safety auditing system.

1. Parse structured JSONL records or API requests into typed call and turn records.
2. Validate input structure and apply speaker-aware policy rules.
3. Detect policy violations using deterministic patterns and structural checks.
4. Aggregate evidence into ALLOW, REVIEW, or BLOCK decisions.
5. Return violation IDs, categories, severity, turn indexes, evidence snippets, and a risk score.
6. Process batches using concurrent workers and evaluate performance with 100,000 synthetic calls.

The design prioritizes explainability and reproducibility. Policy matches remain explicit and auditable, while ambiguous cases can be directed for human review.

## 3. User Interface Design

The primary interface is a JSON REST API. `POST /v1/audit` accepts a structured call and returns a machine-readable audit result. `GET /healthz` provides a health-check endpoint. A command-line interface supports JSONL batch processing and repeatable evaluation.

## 4. System Architecture and Technical Approach

The implementation uses Python dataclasses, immutable records, regular expressions, and `ThreadPoolExecutor`. The audit engine applies speaker-scoped rules for sensitive-data disclosure, credential requests, unqualified financial promises, discrimination, instruction overrides, coercive payment language, and unsupported process claims.

The API validates request content types, JSON structure, and request size, with a maximum body size of 5 MB. The implementation has no third-party runtime dependencies.

## 5. Invariants, Concurrency and Edge Conditions

The main invariants are:

- Empty transcripts and oversized turns produce blocking structural violations.
- High-severity policy violations always result in BLOCK.
- Each input call produces exactly one audit result.
- Batch output count matches input count.
- Duplicate matches for the same rule within a transcript turn are suppressed.

Malformed JSON or invalid request schemas are rejected by the API rather than treated as safe calls. Automated tests cover safe and unsafe transcripts, credential requests, financial promises, prompt injection, malformed input, oversized turns, duplicate detection, batch processing, and API behavior.

## 6. Empirical Benchmarks and Performance Metrics

The latest local synthetic benchmark was executed using Python 3.13 with eight workers.

| Metric | Result |
|---|---:|
| Calls processed | 100,000 |
| Workers | 8 |
| Elapsed time | 4.106 seconds |
| Throughput | 24,352.1 calls/second |
| Average processing time | 41.06 microseconds/call |
| Blocked calls | 10,000 |
| Allowed calls | 90,000 |

The sample dataset produced 3 BLOCK, 1 REVIEW, and 1 ALLOW decision. All 17 automated tests passed. Docker builds successfully using `python:3.13-slim-bookworm`.

These figures represent a synthetic local benchmark, not a production throughput guarantee or live API latency measurement.

## 7. Trade-Off Analysis and Scalability Limits

Regex-based detection provides fast, deterministic, and explainable results, but may miss semantic obfuscation or complex contextual variations. The current batch implementation loads calls into memory, resulting in memory usage that grows with batch size.

At larger scales, potential improvements include streaming JSONL processing, bounded worker queues, backpressure, distributed workers, persistent audit records, and monitoring. A semantic model could be introduced as a secondary signal for ambiguous cases without replacing authoritative policy checks.

## 8. AI Assistance Audit Log

GitHub Copilot was used in VS Code for implementation assistance and test scaffolding. One generated constructor in `src/audit.py` contained an accidental extra token sequence and failed Python parsing. I reproduced the error, inspected the source, corrected the constructor, and reran the test suite. Final claims are based on executed tests and benchmark results rather than generated-code assumptions.