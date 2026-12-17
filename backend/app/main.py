

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import models, schemas
from app.database import Base, engine, get_db, SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        tenant = db.scalar(
            select(models.Tenant).where(
                models.Tenant.name == "callflow"
            )
        )

        if tenant is None:
            db.add(models.Tenant(name="callflow"))
            db.commit()

    yield


app = FastAPI(
    title="CallFlow AI API",
    lifespan=lifespan,
)

DbSession = Annotated[Session, Depends(get_db)]


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(
    "/jobs",
    response_model=schemas.JobResponse,
    status_code=201,
)
def create_job(
    payload: schemas.JobCreate,
    db: DbSession,
):
    tenant = db.scalar(
        select(models.Tenant).where(
            models.Tenant.name == "callflow"
        )
    )

    if tenant is None:
        raise HTTPException(
            status_code=500,
            detail="Demo tenant not found",
        )

    job = models.Job(
        tenant_id=tenant.id,
        recording_id=payload.recording_id,
        audio_path=payload.audio_path,
        status="pending",
        next_step="transcribe",
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job



@app.get(
    "/jobs/{job_id}",
    response_model=schemas.JobResponse,
)
def get_job(job_id: int, db: DbSession):
    job = db.scalar(
        select(models.Job)
        .join(models.Tenant)
        .where(
            models.Job.id == job_id,
            models.Tenant.name == "callflow",
        )
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job


@app.get(
    "/jobs/{job_id}/actions",
    response_model=schemas.JobActionsResponse,
)
def get_job_actions(job_id: int, db: DbSession):
    job = db.scalar(
        select(models.Job)
        .join(models.Tenant)
        .where(
            models.Job.id == job_id,
            models.Tenant.name == "callflow",
        )
    )

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    actions = db.scalars(
        select(models.WorkflowAction)
        .where(
            models.WorkflowAction.job_id == job.id,
            models.WorkflowAction.tenant_id == job.tenant_id,
        )
        .order_by(models.WorkflowAction.id)
    ).all()

    return {
        "job_id": job.id,
        "actions": [
            {
                "id": action.id,
                "type": action.action_type,
                "status": action.status,
                "details": action.request_body,
            }
            for action in actions
        ],
    }
