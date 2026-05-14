from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel

from .models import JobStatus


class JobResponse(BaseModel):
    id: UUID
    filename: str
    status: JobStatus
    result: Optional[Any] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    job_id: UUID
    status: JobStatus
    message: str


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str = "1.0.0"
