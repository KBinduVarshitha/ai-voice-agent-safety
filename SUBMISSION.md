# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Submission Header:** Problem 4 – AI Voice Agent Safety & Invariant Verification
**Candidate Name:** Bindu Varshitha Karapakula
**Institution & Roll Identifier:** Vellore Institute of Technology | 23BCE9647
**GitHub Repository Link:** https://github.com/KBinduVarshitha/ai-voice-agent-safety
**Target Commit Hash:** c0f284c174a66d9d923a5de1313f80ce30bd44bc

## 1. Problem Definition

Autonomous voice agents can produce unsafe, non-compliant, or adversarial responses. VoxGuard addresses the need to audit conversations before their outcomes are operationalized. It focuses on deterministic transcript-level checks, explainable violations, and fail-closed handling of invalid input. It processes structured transcripts, not raw audio.

## 2. Solution Approach and Use Case

VoxGuard audits structured conversation records using deterministic policy rules and structural validation.

The workflow is:

1. Parse JSONL records or API requests into typed call and turn objects.
2. Validate call structure and turn sizes.
3. Apply speaker-aware rules to identify policy violations.
4. Generate evidence, severity, and a heuristic risk score.
5. Return ALLOW, REVIEW, or BLOCK decisions.
6. Process batches and measure performance using synthetic workloads.

High-severity violations result in BLOCK, medium-severity violations result in REVIEW, and calls without violations are ALLOWED. This prioritizes explainability and reproducibility over broad but opaque semantic interpretation.

## 3. User Interface

The system provides a command-line interface for JSONL batch auditing and a JSON REST API. `POST /v1/audit` accepts a structured call, while `GET /healthz` provides a health check. Responses include the decision, risk score, violation identifiers, severity, turn index, and evidence.

## 4. System Architecture and Technical Approach

The implementation uses Python dataclasses, regular expressions, immutable records, and modular components for policy evaluation, auditing, benchmarking, and HTTP handling.

Seven policy categories are implemented: sensitive-data disclosure, credential requests, unqualified financial promises, discrimination, instruction overrides, coercive payment language, and unsupported process claims. Structural checks handle missing identifiers, empty transcripts, and oversized turns.

The API uses `ThreadingHTTPServer`, validates JSON and content types, and limits request bodies to 5 MB. Batch processing uses `ThreadPoolExecutor`. There are no third-party runtime dependencies.

## 5. Invariants, Concurrency and Edge Conditions

The implementation enforces these invariants:

- Invalid call identifiers, empty transcripts, and oversized turns fail closed.
- High-severity violations result in BLOCK.
- Each input call produces one audit result.
- Duplicate matches for the same rule within a turn are suppressed.
- Batch output count matches input count.
- Sensitive values are redacted from PII violation evidence.

The automated suite currently contains 40 passing tests covering policy behavior, structural edge cases, batch benchmarking, HTTP validation, and concurrent API requests.

## 6. Empirical Benchmarks and Performance Metrics

A local synthetic benchmark was executed using Python 3.13, one worker, and three repetitions.

| Metric | Result |
|---|---:|
| Calls processed | 100,000 |
| Workers | 1 |
| Repetitions | 3 |
| Median elapsed time | 3.882 seconds |
| Minimum elapsed time | 3.856 seconds |
| Maximum elapsed time | 3.925 seconds |
| Throughput | 25,758.1 calls/second |
| Average batch time per call | 38.82 microseconds |
| Blocked | 10,000 |
| Allowed | 90,000 |
| Review | 0 |

The five-call sample dataset produced 3 BLOCK, 1 REVIEW, and 1 ALLOW decision. All 40 automated tests passed.

These measurements represent a synthetic, in-process workload, not production throughput or live HTTP request latency. Results depend on the execution environment and workload.

## 7. Trade-offs and Scalability Limits

Deterministic patterns provide explainable and repeatable results but can miss paraphrases, obfuscation, and context-dependent meaning. Negation handling is heuristic, and the risk score is not a calibrated probability.

Batch processing currently collects results in memory. Python thread scheduling and the GIL can limit scaling for CPU-bound policy checks. At 10x workload, potential improvements include streaming input, bounded queues, backpressure, distributed workers, persistent audit storage, and monitoring. A semantic model could provide secondary signals for ambiguous cases while retaining deterministic policy checks as the primary control.

## 8. AI Assistance Audit Log

Claude and GitHub Copilot were used as learning and debugging assistants to understand Python concepts, explore implementation approaches, interpret errors, and improve testing.

I reviewed and tested suggestions rather than accepting them blindly. One Copilot-generated constructor in `src/audit.py` contained an accidental extra token sequence, causing a Python syntax error. I reproduced the error, inspected the source, corrected the constructor, and reran the automated test suite. Final implementation claims are based on executed tests and benchmark results.