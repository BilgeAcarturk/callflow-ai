
import uuid
from datetime import datetime, timedelta, timezone

from app.models import Job, Tenant, Transcript, CallExtraction
from app.services.pipeline import save_transcript_checkpoint, save_extraction_checkpoint


def test_transcription_checkpoint(test_db):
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

    saved = save_transcript_checkpoint(
        job_id=job_id,
        token=1,
        worker_id=worker_id,
        masked_text="Merhaba, ben [PERSON].",
        session_factory=test_db,
    )

    assert saved is True

    with test_db() as db:
        saved_job = db.get(Job, job_id)
        transcript = db.query(Transcript).filter_by(
            job_id=job_id
        ).one()

        assert saved_job.next_step == "extract"
        assert transcript.masked_text == "Merhaba, ben [PERSON]."
        assert transcript.tenant_id == saved_job.tenant_id
        assert saved_job.status == "pending"
        assert saved_job.next_step == "extract"
        assert saved_job.worker_id is None
        assert saved_job.lease_until is None
        assert saved_job.fencing_token == 1


def test_extraction_checkpoint(test_db):
    worker_id = str(uuid.uuid4())

    with test_db.begin() as db:
        tenant = Tenant(name=f"test-{uuid.uuid4()}")
        db.add(tenant)
        db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"TEST-{uuid.uuid4()}",
            status="processing",
            next_step="extract",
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

    actions = {
        "meeting_requested": True,
        "complaint_detected": True,
        "requested_date_text": "Önümüzdeki salı günü",
        "requested_time": "14:00",
        "complaint_summary": "Hizmetten memnun değil.",
    }

    saved = save_extraction_checkpoint(
        job_id=job_id,
        token=2,
        worker_id=worker_id,
        actions=actions,
        session_factory=test_db,
    )

    assert saved is True

    with test_db() as db:
        saved_job = db.get(Job, job_id)

        extraction = db.query(CallExtraction).filter_by(
            job_id=job_id
        ).one()

        assert saved_job.status == "pending"
        assert saved_job.next_step == "workflow"
        assert saved_job.worker_id is None
        assert saved_job.lease_until is None
        assert saved_job.fencing_token == 2

        assert extraction.tenant_id == tenant.id
        assert extraction.actions == actions
