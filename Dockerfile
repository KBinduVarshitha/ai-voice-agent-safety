FROM python:3.12.10-slim-bookworm

WORKDIR /app
COPY README.md SUBMISSION.md pyproject.toml ./
COPY src ./src
COPY tests ./tests
COPY sample_calls.jsonl ./

RUN python -m unittest discover -s tests -v

CMD ["python", "src/main.py", "--input", "sample_calls.jsonl", "--benchmark"]
