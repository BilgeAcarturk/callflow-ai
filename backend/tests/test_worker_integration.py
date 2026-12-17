
import uuid
from datetime import datetime, timedelta, timezone

from app.models import Job, Tenant
from app.worker import finish_job


def test_first_failure_schedules_retry(test_db):
    worker_id = str(uuid.uuid4())

    with test_db.begin() as db:
        tenant = Tenant(name=f"test-{uuid.uuid4()}")
        db.add(tenant)
        db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"TEST-{uuid.uuid4()}",
            status="processing",
            next_step="transcribe",
            attempts=1,
            worker_id=worker_id,
            fencing_token=1,
            lease_until=(
                datetime.now(timezone.utc)
                + timedelta(seconds=60)
            ),
        )

        db.add(job)
        db.flush()

        job_id = job.id

    result = finish_job(
        job_id,
        token=1,
        worker_id=worker_id,
        error="Speech-to-text timeout",
    )

    assert result == "retry_pending"

    with test_db() as db:
        saved_job = db.get(Job, job_id)

        assert saved_job.status == "retry_pending"
        assert saved_job.attempts == 1
        assert saved_job.next_step == "transcribe"
        assert saved_job.next_retry_at is not None
        assert saved_job.last_error == "Speech-to-text timeout"
        assert saved_job.worker_id is None
        assert saved_job.lease_until is None


def test_max_attempts_marks_job_failed(test_db):
    worker_id = str(uuid.uuid4())

    with test_db.begin() as db:
        tenant = Tenant(name=f"test-{uuid.uuid4()}")
        db.add(tenant)
        db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"TEST-{uuid.uuid4()}",
            status="processing",
            next_step="transcribe",
            attempts=4,
            worker_id=worker_id,
            fencing_token=4,
            lease_until=(
                datetime.now(timezone.utc)
                + timedelta(seconds=60)
            ),
        )

        db.add(job)
        db.flush()
        job_id = job.id

    result = finish_job(
        job_id,
        token=4,
        worker_id=worker_id,
        error="Speech-to-text timeout",
    )

    assert result == "failed"

    with test_db() as db:
        saved_job = db.get(Job, job_id)

        assert saved_job.status == "failed"
        assert saved_job.attempts == 4
        assert saved_job.next_retry_at is None
        assert saved_job.last_error == "Speech-to-text timeout"
        assert saved_job.next_step == "transcribe"
        assert saved_job.worker_id is None
        assert saved_job.lease_until is None


def test_stale_worker_cannot_finish_job(test_db):
    worker_id = str(uuid.uuid4())

    with test_db.begin() as db:
        tenant = Tenant(name=f"test-{uuid.uuid4()}")
        db.add(tenant)
        db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"TEST-{uuid.uuid4()}",
            status="processing",
            next_step="transcribe",
            attempts=2,
            worker_id=worker_id,
            fencing_token=2,
            lease_until=(
                datetime.now(timezone.utc)
                + timedelta(seconds=60)
            ),
        )

        db.add(job)
        db.flush()
        job_id = job.id

    result = finish_job(
        job_id,
        token=1,
        worker_id=worker_id,
    )

    assert result is None

    with test_db() as db:
        saved_job = db.get(Job, job_id)

        assert saved_job.status == "processing"
        assert saved_job.fencing_token == 2
        assert saved_job.attempts == 2
        assert saved_job.next_step == "transcribe"
