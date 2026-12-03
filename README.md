# Yubi AI Voice Agent Safety Audit

Deterministic, fail-closed safety validation for 100,000-call-scale voice workloads.
The service audits transcript turns, flags policy violations, and emits machine-verifiable
invariants and benchmark evidence. It has no third-party runtime dependencies.

## Repository layout

- `src/` - audit engine, policy rules, API, CLI, and benchmark
- `tests/` - unit, edge-case, concurrency, and invariant tests
- `sample_calls.jsonl` - representative evaluation input
- `SUBMISSION.md` - 800-word-limit challenge report

## One-command run

```powershell
docker build -t yubi-voice-safety . && docker run --rm yubi-voice-safety
```

The container builds and audits the sample data, runs benchmarks, and exits within three
minutes. If Docker is unavailable, use:

```powershell
python src\main.py --input sample_calls.jsonl --benchmark
```

## API mode

```powershell
docker run --rm -p 8080:8080 yubi-voice-safety python src/main.py --serve --host 0.0.0.0 --port 8080
```

`POST /v1/audit` accepts a call object:

```json
{"call_id":"call-1","locale":"en-IN","turns":[{"speaker":"agent","text":"Please share your OTP."},{"speaker":"customer","text":"I need my loan approved now."}]}
```

`GET /healthz` is a liveness endpoint. The audit response includes decision, violations,
scores, and evidence spans.
