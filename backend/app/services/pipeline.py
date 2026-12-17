
from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import Job, Transcript, CallExtraction
from sqlalchemy import func
from app.services.masking import mask_personal_data
from app.services.transcription import transcribe_audio


def process_transcription(job_id: int, audio_path: str) -> str:
    with SessionLocal() as db:
        job = db.get(Job, job_id)

        if job is None:
            raise ValueError(f"Job {job_id} not found")

        tenant_id = job.tenant_id

    raw_text = transcribe_audio(audio_path)
    masked_text = mask_personal_data(raw_text)

    with SessionLocal.begin() as db:
        job = db.get(Job, job_id)

        if job is None or job.tenant_id != tenant_id:
            raise ValueError("Job not found or tenant mismatch")

        existing = db.scalar(
            select(Transcript).where(
                Transcript.job_id == job_id
            )
        )

        if existing is None:
            db.add(
                Transcript(
                    job_id=job_id,
                    tenant_id=tenant_id,
                    masked_text=masked_text,
                )
            )
        else:
            existing.masked_text = masked_text

    return masked_text

def save_transcript_checkpoint(
        job_id: int,
        token: int,
        worker_id: str,
        masked_text: str,
        session_factory=SessionLocal,
) -> bool:
        with session_factory.begin() as db:
             job = db.scalar(
                  select(Job)
                  .where(
                       Job.id==job_id,
                       Job.worker_id==worker_id,
                       Job.fencing_token==token,
                       Job.status=="processing",
                       Job.lease_until > func.now(),
                  )
                  .with_for_update()
             )

             if job is None:
                  return False
             if job.next_step != "transcribe":
                  return False

             transcript = db.scalar(
                  select(Transcript).where(
                       Transcript.job_id==job_id
                  )
             )

             if transcript is None:
                  db.add(
                       Transcript(
                            job_id=job.id,
                            tenant_id=job.tenant_id,
                            masked_text=masked_text,
                       )
                  )
             else:
                  if transcript.tenant_id != job.tenant_id:
                       raise ValueError("Tenant mismatch")

                  transcript.masked_text=masked_text

             job.next_step="extract"
             job.status="pending"
             job.worker_id=None
             job.lease_until=None

        return True


def save_extraction_checkpoint(
    job_id: int,
    token: int,
    worker_id: str,
    actions: dict,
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
                Job.next_step == "extract",
                Job.lease_until > func.now(),
            )
            .with_for_update()
        )

        if job is None:
            return False

        existing = db.scalar(
            select(CallExtraction).where(
                CallExtraction.job_id == job_id
            )
        )

        if existing is None:
            db.add(
                CallExtraction(
                    job_id=job.id,
                    tenant_id=job.tenant_id,
                    actions=actions,
                )
            )
        else:
            if existing.tenant_id != job.tenant_id:
                raise ValueError("Tenant mismatch")

            existing.actions = actions

        job.next_step = "workflow"
        job.status = "pending"
        job.worker_id = None
        job.lease_until = None

    return True
