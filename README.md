# CallFlow AI

**Local AI-powered call processing and workflow automation**

CallFlow AI is a backend system that processes Turkish audio recordings, converts speech into text, detects meeting requests and complaints, and stores structured workflow actions in PostgreSQL.

The project combines speech recognition, local language models, background job processing, and fault-tolerant workflow design.

## Features

- Turkish speech transcription using Whisper.cpp
- Rule-based personal information masking
- Structured information extraction using a local Qwen3 4B model through Ollama
- Rule-based extraction baseline for comparison
- PostgreSQL-backed background job processing
- Worker leases, heartbeat renewal, fencing tokens, and retry handling
- Transactional checkpoints for recovery
- REST API with FastAPI
- Automated tests using Pytest

## Architecture

```text
Audio Recording
      |
      v
Whisper.cpp
      |
      v
PII Masking
      |
      v
Extraction
  |         |
Rule-based  Qwen3 (Ollama)
  |         |
  +----+----+
       |
       v
PostgreSQL Workflow Actions
       |
       v
FastAPI
```

## Technology Stack

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Whisper.cpp, Ollama, Qwen3 4B, Docker Compose, uv, Pytest.

## Processing Pipeline

1. **Transcribe:** Convert audio to Turkish text and apply basic personal data masking.
2. **Extract:** Detect meeting requests, complaints, dates, times, and complaint summaries.
3. **Workflow:** Persist structured actions and mark the processing job as completed.

Each processing stage is checkpointed in PostgreSQL.

## Model Evaluation

On a small evaluation set containing 12 synthetic Turkish conversations:

| Task | Rule-based F1 | Qwen3 4B F1 |
|---|---:|---:|
| Meeting detection | 0.667 | 1.000 |
| Complaint detection | 0.600 | 1.000 |

These results are preliminary and do not establish real-world accuracy.

## Project Status

The end-to-end audio processing pipeline has been tested locally using both rule-based extraction and Qwen3.

The current project is a development prototype, not a production-ready service.

## Limitations

- Personal data masking is regex-based and does not guarantee complete anonymization.
- Speech recognition errors may propagate into extraction results.
- The API uses a single demo tenant and does not implement production authentication.
- Workflow actions represent extracted requests, not confirmed appointments or resolved complaints.
- Model evaluation currently uses a small synthetic dataset.
- Whisper setup currently targets macOS.

## Local Development Setup

### Requirements

- Python 3.12
- uv
- Docker Desktop
- Homebrew (macOS)
- Ollama (optional, for LLM extraction)

### 1. Clone the repository

```bash
git clone https://github.com/BilgeAcarturk/callflow-ai.git
cd callflow-ai
```

### 2. Start PostgreSQL

```bash
bash scripts/setup-db.sh
```

This starts PostgreSQL using Docker Compose and creates a separate test database if necessary.

PostgreSQL is accessible locally on port `55434`.

### 3. Install Python dependencies

```bash
cd backend
uv sync --frozen
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

For integration tests:

```bash
cp .env.example .env.test
```

The example configuration uses local development credentials. Change them for any non-local deployment.

### 5. Install Whisper

From the backend directory, return to the repository root:

```bash
cd ..
bash scripts/setup-whisper.sh
cd backend
```

The script installs missing system dependencies on macOS and downloads the Whisper base model if necessary.

### 6. Optional: Configure local LLM extraction

Install and start Ollama, then run:

```bash
ollama pull qwen3:4b
```

Set `EXTRACTION_PROVIDER=llm` to enable Qwen3 extraction. Otherwise, rule-based extraction is used.

### 7. Start the API

From `backend/`:

```bash
uv run python -m uvicorn app.main:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

### 8. Run the worker

From another terminal inside `backend/`:

```bash
uv run python -m app.worker
```

For local LLM extraction:

```bash
EXTRACTION_PROVIDER=llm uv run python -m app.worker
```

### 9. Run automated tests

```bash
uv run --env-file .env.test python -m pytest tests/ -q
```

### 10. Evaluate extraction quality

Rule-based baseline:

```bash
uv run python -m evaluation.evaluate_baseline
```

Local Qwen3 evaluation:

```bash
uv run python -m evaluation.evaluate_llm
```

The LLM evaluation requires a running Ollama instance and the downloaded Qwen3 model.

## Deployment Notes

Docker Compose currently provisions PostgreSQL only. The API, worker, Whisper, and Ollama run as local processes.

This project is intended for development and educational demonstration, not production deployment.

## License

No license has been selected yet.