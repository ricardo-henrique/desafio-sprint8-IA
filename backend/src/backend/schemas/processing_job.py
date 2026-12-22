import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ..models.processing_job import JobStatus


class ProcessingJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    analysis_id: uuid.UUID | None
    task_name: str
    status: JobStatus
    attempts: int
    max_attempts: int
    last_error: str | None
    created_at: datetime
    updated_at: datetime
