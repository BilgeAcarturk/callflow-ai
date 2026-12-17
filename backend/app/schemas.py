
from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    recording_id: str = Field(
        min_length=1,
        max_length=100,
    )

    audio_path: str = Field(
        min_length=1,
        max_length=500,
    )


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    recording_id: str
    audio_path: str | None
    status: str
    next_step: str
    attempts: int


class WorkflowActionResponse(BaseModel):
    id: int
    type: str
    status: str
    details: dict


class JobActionsResponse(BaseModel):
    job_id: int
    actions: list[WorkflowActionResponse]
