
FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN adduser --system --group appuser

COPY --chown=appuser:appuser README.md SUBMISSION.md pyproject.toml ./
COPY --chown=appuser:appuser src ./src
COPY --chown=appuser:appuser tests ./tests
COPY --chown=appuser:appuser sample_calls.jsonl ./

USER appuser

RUN python -m unittest discover -s tests -v

CMD ["python", "src/main.py", "--input", "sample_calls.jsonl", "--benchmark"]
