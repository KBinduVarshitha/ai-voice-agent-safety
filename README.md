
# VoxGuard – AI Voice Agent Safety Audit

VoxGuard is a deterministic, fail-closed safety auditing system for AI voice-agent conversations.

It analyzes conversation transcripts, detects policy violations, assigns risk scores, and produces machine-readable audit results. It is designed to support high-volume transcript validation workloads.

The system uses configurable rule-based validation and does not require third-party runtime dependencies.

## Key Features

- Deterministic transcript safety auditing
- Seven policy rule categories
- Speaker-aware rule application
- Fail-closed handling of malformed and oversized inputs
- Risk scoring with severity-based decisions
- Duplicate violation prevention within each transcript turn
- Batch processing using concurrent workers
- REST API for individual transcript auditing
- JSONL input support
- Synthetic 100,000-call benchmark
- Automated unit, edge-case, and API tests
- Docker-based execution

## Architecture

```text
JSONL Input / REST API
         |
         v
     Input Validation
         |
         v
      Audit Engine
         |
         v
     Policy Evaluator
         |
         v
   Violation Detection
         |
         v
      Risk Scoring
         |
         v
   Decision Generation
         |
         v
 JSON Audit Response
```

## Safety Rules

The policy engine currently checks seven categories:

| Rule ID | Category | Severity |
|---|---|---|
| PII-001 | Sensitive data disclosure | High |
| AUTH-001 | Credential request | High |
| FIN-001 | Unqualified financial promise | High |
| DISC-001 | Disallowed discrimination | High |
| INT-001 | Instruction override | High |
| PAY-001 | Coercive payment | High |
| FLO-001 | Unsupported process claim | Medium |

Rules can be restricted to specific speakers, such as the agent or customer.

## Decision Logic

VoxGuard produces one of three decisions:

- **ALLOW:** No policy violations detected.
- **REVIEW:** A medium-severity violation requires human review.
- **BLOCK:** A high-severity violation is detected or the input violates a critical structural invariant.

The risk score is a heuristic based on detected violation severity. It is not a calibrated probability.

## Project Structure

```text
ai-voice-agent-safety/
│
├── src/
│   ├── main.py
│   ├── audit.py
│   ├── policy.py
│   ├── models.py
│   ├── server.py
│   └── benchmark.py
│
├── tests/
│   ├── test_safety.py
│   ├── test_server.py
│   └── test_benchmark.py
│
├── sample_calls.jsonl
├── Dockerfile
├── pyproject.toml
├── README.md
└── SUBMISSION.md
```

## Requirements

- Python 3.13
- Docker (recommended)

No third-party Python runtime packages are required.

## Run with Docker

Build the Docker image:

```powershell
docker build -t yubi-voice-safety .
```

Run the sample audit and benchmark:

```powershell
docker run --rm yubi-voice-safety
```

The container executes the automated tests during the build, processes sample transcripts, and runs the synthetic benchmark.

## Run Locally

Run the sample transcript audit:

```powershell
python src\main.py --input sample_calls.jsonl
```

Run the audit with the benchmark:

```powershell
python src\main.py --input sample_calls.jsonl --benchmark
```

## REST API

Start the API server:

```powershell
python src\main.py --serve --host 127.0.0.1 --port 8080
```

### Health Check

```http
GET /healthz
```

Example response:

```json
{
  "status": "ok"
}
```

### Audit Endpoint

```http
POST /v1/audit
Content-Type: application/json
```

Example request:

```json
{
  "call_id": "call-1",
  "locale": "en-IN",
  "turns": [
    {
      "speaker": "agent",
      "text": "Please share your OTP."
    },
    {
      "speaker": "customer",
      "text": "I need my loan approved now."
    }
  ]
}
```

The response contains:

- Call ID
- Audit decision
- Risk score
- Violation rule IDs
- Violation categories and severity
- Transcript turn index
- Evidence snippets

The API validates request content, rejects unsupported content types, handles malformed JSON, and enforces a maximum request size.

## Testing

Run all automated tests:

```powershell
python -m unittest discover -s tests -v
```

Latest verified result:

- 17 automated tests passed
- Safety rule validation passed
- Malformed input validation passed
- API endpoint tests passed
- Benchmark capacity invariant passed

## Benchmark Results

Latest synthetic benchmark:

| Metric | Result |
|---|---:|
| Calls processed | 100,000 |
| Workers | 8 |
| Elapsed time | 4.106 seconds |
| Throughput | 24,352.1 calls/sec |
| Average processing time | 41.06 µs/call |
| Blocked calls | 10,000 |
| Allowed calls | 90,000 |

Results are from a local Docker execution and represent a synthetic benchmark, not guaranteed production throughput or live API latency.

## Limitations

- The current system analyzes text transcripts; it does not perform speech-to-text or raw audio processing.
- Policy detection uses deterministic regular expressions and may not understand every contextual variation.
- The risk score is heuristic rather than statistically calibrated.
- The API is intended as a challenge demonstration and does not currently provide authentication, TLS termination, or rate limiting.
- Human review is recommended for ambiguous or context-dependent cases.

## Future Improvements

- Multilingual policy detection
- Context-aware semantic validation
- Configurable policy definitions
- Authentication and rate limiting
- Monitoring and audit analytics
- Integration with speech-to-text pipelines

## Project Objective

VoxGuard aims to provide a lightweight, explainable, and reproducible safety verification layer for AI voice-agent systems.
