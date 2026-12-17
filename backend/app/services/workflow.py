
from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import Job, CallExtraction, WorkflowAction


def _create_missing_actions(db, job, extraction):
    actions = extraction.actions

    payloads = {}

    if actions.get("complaint_detected"):
        payloads["complaint"] = {
            "call_id": job.recording_id,
            "summary": actions.get("complaint_summary"),
        }

    if actions.get("meeting_requested"):
        payloads["meeting"] = {
            "call_id": job.recording_id,
            "requested_date": actions.get("requested_date_text"),
            "requested_time": actions.get("requested_time"),
        }

    for action_type, body in payloads.items():
        existing = db.scalar(
            select(WorkflowAction).where(
                WorkflowAction.job_id == job.id,
                WorkflowAction.tenant_id == job.tenant_id,
                WorkflowAction.action_type == action_type,
            )
        )

        if existing is not None:
            continue

        db.add(
            WorkflowAction(
                job_id=job.id,
                tenant_id=job.tenant_id,
                action_type=action_type,
                idempotency_key=(
                    f"{job.tenant_id}:{job.id}:{action_type}"
                ),
                request_body=body,
                status="pending",
            )
        )


def _get_extraction(db, job):
    extraction = db.scalar(
        select(CallExtraction).where(
            CallExtraction.job_id == job.id,
            CallExtraction.tenant_id == job.tenant_id,
        )
    )

    if extraction is None:
        raise ValueError("Extraction not found")

    return extraction


def prepare_workflow_actions(
    job_id: int,
    session_factory=None,
) -> list[dict]:
    if session_factory is None:
        session_factory = SessionLocal

    with session_factory.begin() as db:
        job = db.scalar(
            select(Job)
            .where(
                Job.id == job_id,
                Job.next_step == "workflow",
                Job.status == "pending",
            )
            .with_for_update()
        )

        if job is None:
            raise ValueError("Job is not ready for workflow")

        extraction = _get_extraction(db, job)

        _create_missing_actions(db, job, extraction)
        db.flush()

        saved_actions = db.scalars(
            select(WorkflowAction).where(
                WorkflowAction.job_id == job.id,
                WorkflowAction.tenant_id == job.tenant_id,
            )
        ).all()

        return [
            {
                "id": action.id,
                "type": action.action_type,
                "status": action.status,
            }
            for action in saved_actions
        ]


def save_workflow_checkpoint(
    job_id: int,
    token: int,
    worker_id: str,
    session_factory=None,
) -> bool:
    if session_factory is None:
        session_factory = SessionLocal

    with session_factory.begin() as db:
        job = db.scalar(
            select(Job)
            .where(
                Job.id == job_id,
                Job.worker_id == worker_id,
                Job.fencing_token == token,
                Job.status == "processing",
                Job.next_step == "workflow",
                Job.lease_until > func.now(),
            )
            .with_for_update()
        )

        if job is None:
            return False

        extraction = _get_extraction(db, job)

        _create_missing_actions(db, job, extraction)

        job.status = "completed"
        job.next_step = "done"
        job.worker_id = None
        job.lease_until = None
        job.next_retry_at = None
        job.last_error = None

    return True
