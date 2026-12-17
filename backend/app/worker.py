import os
import time
import uuid
import threading

from datetime import datetime, timedelta, timezone
from sqlalchemy import select, update, func, or_, and_
from app.database import SessionLocal
from app.models import Job, Transcript
from app.retry import calculate_retry_delay, MAX_ATTEMPTS
from app.services.workflow import save_workflow_checkpoint
from app.services.transcription import transcribe_audio
from app.services.masking import mask_personal_data
from app.services.pipeline import save_transcript_checkpoint, save_extraction_checkpoint
from app.services.extraction_router import run_extraction

LEASE_SECONDS = 30
HEARTBEAT_SECONDS = 5
JOB_TIMEOUT_SECONDS = 180

SIMULATED_WORK_SECONDS = float(os.getenv("SIMULATED_WORK_SECONDS", "8"))

def claim_job(worker_id):
    with SessionLocal.begin() as db:
        statement = (
            select(Job)
            .where(
                or_(
                    and_(
                        Job.next_step == "transcribe",
                        Job.audio_path.is_not(None),
                    ),
                    Job.next_step == "extract",
                    Job.next_step == "workflow",
                ),
                or_(
                    Job.status == "pending",
                    and_(
                        Job.status == "retry_pending",
                        Job.next_retry_at <= func.now(),
                    ),
                    and_(
                        Job.status == "processing",
                        Job.lease_until < func.now(),
                    ),
                ),
            )

            .order_by(Job.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )

        job = db.scalar(statement)

        if job is None:
            return None

        job.status = "processing"
        job.worker_id = worker_id

        job.lease_until = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS))
        job.next_retry_at = None
        job.fencing_token += 1
        job.attempts += 1

        return job.id, job.fencing_token

def finish_job(job_id, token, worker_id, error=None):
    with SessionLocal.begin() as db:
        job = db.scalar(
            select(Job)
            .where(
                Job.id == job_id,
                Job.worker_id == worker_id,
                Job.fencing_token == token,
                Job.status == "processing",
                Job.lease_until > func.now(),
            )
            .with_for_update()
        )

        if job is None:
            return None

        if error is None:
            job.status = "completed"
            job.next_step = "done"
            job.next_retry_at = None
            job.last_error = None

        else:
            job.last_error = str(error)[:500]

            if job.attempts < MAX_ATTEMPTS:
                delay = calculate_retry_delay(job.attempts)

                job.status = "retry_pending"
                job.next_retry_at = (datetime.now(timezone.utc)+ timedelta(seconds=delay))

            else:
                job.status = "failed"
                job.next_retry_at = None

        job.worker_id = None
        job.lease_until = None

        final_status = job.status

    return final_status


def process_job(job_id, token, worker_id):
    deadline = time.monotonic() + JOB_TIMEOUT_SECONDS

    stop_event = threading.Event()
    lost_event = threading.Event()

    heartbeat = threading.Thread(
        target=heartbeat_loop,
        args=(
            job_id,
            token,
            worker_id,
            stop_event,
            lost_event,
            deadline,
        ),
        daemon=True,
    )

    heartbeat.start()

    try:
        with SessionLocal() as db:
            job = db.get(Job, job_id)

            if job is None:
                raise ValueError("Job not found")

            next_step = job.next_step
            audio_path = job.audio_path

            if next_step == "extract":
                transcript = db.scalar(
                    select(Transcript).where(
                        Transcript.job_id == job_id,
                        Transcript.tenant_id == job.tenant_id,
                    )
                )

                if transcript is None:
                    raise ValueError("Transcript not found")

                masked_text = transcript.masked_text

        if next_step == "transcribe":
            if not audio_path:
                raise ValueError("Audio path not found")

            print(f"Job {job_id}: transcription started")

            raw_text = transcribe_audio(audio_path)

            if lost_event.is_set():
                print(f"Job {job_id}: lease lost")
                return

            if time.monotonic() >= deadline:
                raise TimeoutError("Job processing timeout")

            masked_text = mask_personal_data(raw_text)

            saved = save_transcript_checkpoint(
                job_id=job_id,
                token=token,
                worker_id=worker_id,
                masked_text=masked_text,
            )

            if saved:
                print(f"Job {job_id}: transcript saved")
                print(f"Job {job_id}: next_step = extract")
            else:
                print(f"Job {job_id}: checkpoint rejected")

        elif next_step == "extract":
            print(f"Job {job_id}: extraction started")

            actions = run_extraction(masked_text)

            if lost_event.is_set():
                print(f"Job {job_id}: lease lost")
                return

            if time.monotonic() >= deadline:
                raise TimeoutError("Job processing timeout")

            saved = save_extraction_checkpoint(
                job_id=job_id,
                token=token,
                worker_id=worker_id,
                actions=actions,
            )

            if saved:
                print(f"Job {job_id}: extraction saved")
                print(f"Job {job_id}: next_step = workflow")
            else:
                print(f"Job {job_id}: checkpoint rejected")

        elif next_step == "workflow":
            print(f"Job {job_id}: workflow started")

            if lost_event.is_set():
                print(f"Job {job_id}: lease lost")
                return

            if time.monotonic() >= deadline:
                raise TimeoutError("Job processing timeout")

            saved = save_workflow_checkpoint(
                job_id=job_id,
                token=token,
                worker_id=worker_id,
            )

            if saved:
                print(f"Job {job_id}: workflow completed")
            else:
                print(f"Job {job_id}: workflow checkpoint rejected")

        else:
            raise ValueError(f"Unknown step: {next_step}")

    except Exception as exc:
        print(
            f"Job {job_id}: processing error: "
            f"{type(exc).__name__}: {exc}"
        )

        if not lost_event.is_set():
            result = finish_job(
                job_id,
                token,
                worker_id,
                error=type(exc).__name__,
            )

            print(f"Job {job_id}: {result}")

    finally:
        stop_event.set()
        heartbeat.join(timeout=5)


def run_worker():
    worker_id = str(uuid.uuid4())
    once = os.getenv("WORKER_ONCE", "0") == "1"

    print(f"Worker started: {worker_id}")
    while True:
        claimed = claim_job(worker_id)
        if claimed is None:
            if once:
                print("No available jobs")
                break

            time.sleep(1)
            continue

        job_id, token = claimed

        print(f"Claimed job {job_id}, "
              f"fencing token = {token}")

        process_job(job_id, token, worker_id)

        if once:
            break

def renew_lease(job_id, token, worker_id):
    new_expiration = (datetime.now(timezone.utc) + timedelta(seconds=LEASE_SECONDS))

    with SessionLocal.begin() as db:
        statement = (
            update(Job)
            .where(
                Job.id == job_id,
                Job.fencing_token == token,
                Job.status == "processing",
                Job.lease_until > func.now(),
                Job.worker_id == worker_id,
            )
            .values(lease_until=new_expiration)
        )

        result = db.execute(statement)
        return result.rowcount == 1

def heartbeat_loop(job_id, token, worker_id, stop_event, lost_event, deadline):
    while not stop_event.wait(HEARTBEAT_SECONDS):
        if time.monotonic() >= deadline:
            return

        try:
            renewed = renew_lease(job_id, token, worker_id)
        except Exception as exc:
            print(f"Heartbeat error: {exc}")
            lost_event.set()
            return

        if not renewed:
            print(f"Job {job_id}: lease could not be renewed")
            lost_event.set()
            return

        print(f"Job {job_id}: heartbeat sent")

if __name__ == "__main__":
    run_worker()