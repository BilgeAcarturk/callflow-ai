
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func

from app.models import (
    Job,
    Tenant,
    CallExtraction,
    WorkflowAction,
)

from app.services.workflow import (
    prepare_workflow_actions,
    save_workflow_checkpoint,
)


def create_test_job(test_db, actions):
    with test_db.begin() as db:
        tenant = Tenant(name=f"workflow-test-{uuid.uuid4()}")
        db.add(tenant)
        db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"TEST-{uuid.uuid4()}",
            status="pending",
            next_step="workflow",
        )

        db.add(job)
        db.flush()

        db.add(
            CallExtraction(
                job_id=job.id,
                tenant_id=tenant.id,
                actions=actions,
            )
        )

        return job.id


def count_workflow_actions(test_db, job_id):
    with test_db() as db:
        return db.scalar(
            select(func.count())
            .select_from(WorkflowAction)
            .where(WorkflowAction.job_id == job_id)
        )


def test_creates_meeting_and_complaint(test_db):
    job_id = create_test_job(
        test_db,
        {
            "meeting_requested": True,
            "complaint_detected": True,
            "requested_date_text": "Yarın",
            "requested_time": "14:00",
            "complaint_summary": "Faturada hata var.",
        },
    )

    result = prepare_workflow_actions(
        job_id=job_id,
        session_factory=test_db,
    )

    assert len(result) == 2

    assert {action["type"] for action in result} == {
        "meeting",
        "complaint",
    }

    assert count_workflow_actions(test_db, job_id) == 2


def test_does_not_create_duplicates(test_db):
    job_id = create_test_job(
        test_db,
        {
            "meeting_requested": False,
            "complaint_detected": True,
            "complaint_summary": "Teslimat gecikti.",
        },
    )

    first = prepare_workflow_actions(
        job_id=job_id,
        session_factory=test_db,
    )

    second = prepare_workflow_actions(
        job_id=job_id,
        session_factory=test_db,
    )

    assert first == second
    assert count_workflow_actions(test_db, job_id) == 1


def test_no_actions_when_no_request(test_db):
    job_id = create_test_job(
        test_db,
        {
            "meeting_requested": False,
            "complaint_detected": False,
        },
    )

    result = prepare_workflow_actions(
        job_id=job_id,
        session_factory=test_db,
    )

    assert result == []
    assert count_workflow_actions(test_db, job_id) == 0


def test_workflow_checkpoint_completes_job(test_db):
    job_id = create_test_job(
        test_db,
        {
            "meeting_requested": True,
            "complaint_detected": True,
            "requested_date_text": "Yarın",
            "requested_time": "14:00",
            "complaint_summary": "Fatura hatası.",
        },
    )

    with test_db.begin() as db:
        job = db.get(Job, job_id)
        job.status = "processing"
        job.worker_id = "worker-1"
        job.fencing_token = 3
        job.lease_until = (
            datetime.now(timezone.utc)
            + timedelta(seconds=60)
        )

    saved = save_workflow_checkpoint(
        job_id=job_id,
        token=3,
        worker_id="worker-1",
        session_factory=test_db,
    )

    assert saved is True
    assert count_workflow_actions(test_db, job_id) == 2

    with test_db() as db:
        job = db.get(Job, job_id)

        assert job.status == "completed"
        assert job.next_step == "done"
        assert job.worker_id is None
        assert job.lease_until is None


def test_stale_worker_cannot_complete_workflow(test_db):
    job_id = create_test_job(
        test_db,
        {
            "meeting_requested": False,
            "complaint_detected": True,
            "complaint_summary": "Teslimat gecikti.",
        },
    )

    with test_db.begin() as db:
        job = db.get(Job, job_id)
        job.status = "processing"
        job.worker_id = "worker-new"
        job.fencing_token = 5
        job.lease_until = (
            datetime.now(timezone.utc)
            + timedelta(seconds=60)
        )

    saved = save_workflow_checkpoint(
        job_id=job_id,
        token=4,
        worker_id="worker-old",
        session_factory=test_db,
    )

    assert saved is False
    assert count_workflow_actions(test_db, job_id) == 0

    with test_db() as db:
        job = db.get(Job, job_id)
        assert job.status == "processing"
        assert job.next_step == "workflow"
