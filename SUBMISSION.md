# Problem 4 – AI Voice Agent Safety & Invariant Verification

Candidate Name: Bindu Varshitha Karapakula
Institution & Roll Identifier: VIT AP | 23BCE9647
GitHub Repository Link: https://github.com/KBinduVarshitha/ai-voice-agent-safety.git
Target Commit Hash: 9c7cb7fa786f992e8eb763601030f67444e50829

## 1. Problem Definition

An autonomous voice agent produces conversational output for roughly 100,000 calls per day.
The system must detect unsafe, non-compliant, malformed, or adversarial interactions before
decisions are operationalized, while remaining reproducible and auditable. "No violation" must
not be inferred from missing data: malformed transcripts fail closed.

## 2. Solution Approach with Use Case

1. Parse a JSONL call or API request into typed call, turn, and speaker records.
2. Apply deterministic regex and structural policies to agent, customer, and system turns.
3. Aggregate independent evidence into allow, review, or block decisions.
4. Emit violation IDs, categories, severity, turn index, evidence, and a risk score.
5. Batch-process calls concurrently; the benchmark uses 100,000 synthetic calls.

The trade-off favors deterministic explainability over probabilistic-only scoring. Rules can
be changed and audited, and evidence is preserved for human review. Statistical models may
rank ambiguous cases later, but a hard policy match remains a fail-closed control.

## 3. User Interface Design

The primary interface is a JSON HTTP API. `POST /v1/audit` returns a machine-readable decision;
`GET /healthz` supports orchestration. The CLI/JSONL mode is designed for reproducible batch
evaluation and CI.

## 4. System Architecture & Technical Approach

The implementation uses Python dataclasses, immutable value records, regular expressions,
and `ThreadPoolExecutor`. A bounded HTTP body limit prevents oversized API requests.
Deterministic policies cover credential requests, unqualified financial promises,
discrimination, instruction overrides, coercive payment language, and unsupported claims.
Thread pools are appropriate because audit calls are independent and I/O-light. Work is not
shared between calls, so no lock or distributed transaction is required.

## 5. Invariants, Concurrency & Edge Conditions

Invariants: every malformed or empty call is blocked; high-severity matches always block;
oversized turns fail closed; each call produces exactly one decision; and batch result count
equals input count. Tests cover safe calls, credentials, guarantees, prompt injection,
malformed calls, oversized turns, deduplicated evidence, and 100 concurrent inputs.

## 6. Empirical Benchmarks & Performance Metrics

Validation: 9 unit/invariant tests pass. On Windows 11, local Python 3.13, 8 audit workers,
the synthetic 100,000-call benchmark completed in 4.402 seconds at 22,719 calls/second,
with 44.02 microseconds average processing time per call. It produced 10,000 blocks and
90,000 allows. Sample data produced 1 allow, 1 review, and 3 blocks. Docker pins
`python:3.12.10-slim-bookworm`; no third-party runtime dependencies are used.

## 7. Trade-Off Analysis & Scalability Limits

Regex matching is fast and transparent, but semantic obfuscation can evade literal patterns.
At 10× scale, CPU, JSONI/O, and thread scheduling become the likely bottlenecks. Remediation:
partition calls across Kubernetes workers, stream JSONL instead of loading it in memory,
persist immutable audit records, and use bounded queues plus backpressure. Add a versioned
model ensemble as an asynchronous secondary signal only; policy matches remain authoritative.
Memory use is O(calls in batch) today.

## 8. AI Assistance Audit Log

Used GitHub Copilot/Copilot SDK in VS Code for implementation and test scaffolding. One
generated constructor in `src/audit.py` contained an accidental extra token sequence and
failed Python parsing. I reproduced the syntax error, inspected the exact source bytes,
corrected the constructor, and reran the complete test suite. This is why submission claims
are based on executed tests and benchmark output, not generated code assumptions.
