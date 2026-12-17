# Engineering Decisions — CallFlow AI

## 1. Project Scope

CallFlow AI is a local development prototype for processing Turkish customer calls and converting detected requests into structured workflow records.

The system prioritizes a working end-to-end pipeline, recoverable background processing, and reproducible evaluation over additional infrastructure.

## 2. Why FastAPI?

FastAPI provides a lightweight REST API with request validation through Pydantic and automatically generated OpenAPI documentation.

The API handles job creation and status retrieval, while audio processing is performed separately by background workers.

## 3. Why PostgreSQL as a Job Queue?

PostgreSQL stores application data and processing jobs in the same database.

Workers use `SELECT ... FOR UPDATE SKIP LOCKED` to claim jobs without multiple workers selecting the same available row simultaneously.

This avoids introducing a separate message broker for the current project scope.

**Trade-off:** A PostgreSQL-backed queue is suitable for this prototype but may require additional tuning or a dedicated message broker at higher throughput.

## 4. Worker Leases and Heartbeats

When a worker claims a job, it receives a temporary lease.

The worker periodically renews this lease through heartbeats.

If a worker crashes and its lease expires, another worker can reclaim the job.

This provides recovery from certain worker failures without permanently locking jobs.

## 5. Fencing Tokens

Each successful job claim increments a fencing token.

Checkpoint operations verify the worker ID, token, processing status, and lease validity.

This prevents a stale worker from committing a checkpoint after another worker has reclaimed the job.

## 6. Transactional Checkpoints

The processing pipeline consists of three stages:

1. Transcription and masking
2. Structured extraction
3. Workflow action creation

Each stage persists its results together with the corresponding job state transition in a database transaction.

This reduces the risk of inconsistent intermediate states and enables recovery without restarting every successful stage.

## 7. Retry Strategy

Failed processing attempts use exponential backoff with a configured maximum retry count.

Jobs may enter `retry_pending` or `failed` depending on their attempt count.

The implementation provides bounded retries rather than unlimited execution attempts.

## 8. Idempotent Workflow Actions

Workflow actions use a uniqueness constraint on the job ID and action type.

Repeated workflow preparation does not create duplicate actions of the same type for the same job.

Workflow creation and final job completion occur within one database transaction.

## 9. Why Whisper.cpp?

Whisper.cpp enables local speech recognition without requiring a hosted transcription API.

The current application uses a multilingual Whisper base model for Turkish transcription.

**Limitation:** Recognition errors can propagate into downstream extraction. The system does not guarantee transcript accuracy.

## 10. Why Qwen3 Through Ollama?

Qwen3 4B runs locally through Ollama, allowing structured extraction without requiring an external cloud LLM service.

Pydantic JSON schemas define the expected output format.

The extraction provider is configurable, allowing comparison between the rule-based baseline and Qwen3.

## 11. Model Evaluation

A small synthetic dataset of 12 Turkish conversations is used to compare meeting and complaint detection.

| Task | Rule-based F1 | Qwen3 4B F1 |
|---|---:|---:|
| Meeting detection | 0.667 | 1.000 |
| Complaint detection | 0.600 | 1.000 |

These results are preliminary and should not be interpreted as production accuracy.

The evaluation currently focuses on classification rather than end-to-end speech recognition, date resolution, or summary quality.

## 12. Privacy and Security Limitations

Personal information masking currently uses regular expressions and limited name patterns. It does not guarantee complete anonymization.

The API is designed around a single demo tenant. Tenant filtering is implemented, but production authentication and authorization are not.

The system should not process real sensitive customer recordings without additional privacy and security controls.

## 13. Current Limitations

- PostgreSQL, FastAPI, workers, Whisper, and Ollama are not fully containerized together.
- Workflow actions record extracted requests but do not confirm appointments or resolve complaints.
- There is no production authentication system.
- Database schema creation uses SQLAlchemy `create_all()` rather than versioned migrations.
- Speech recognition and extraction accuracy require broader evaluation.
- The supplied setup scripts primarily target local macOS development.

## 14. Future Improvements

Potential future work includes authentication, more comprehensive PII detection, database migrations, structured logging, improved model evaluation, and automated end-to-end tests.