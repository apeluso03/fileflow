import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..auth import get_api_key
from ..database import get_db
from ..models import ApiKey, Job, JobStatus
from ..schemas import UploadResponse
from ..services.storage import storage_service

router = APIRouter()

ALLOWED_EXTENSIONS = {".csv"}


@router.post("/upload", response_model=UploadResponse)
def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    api_key: ApiKey = Depends(get_api_key),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Only CSV files are accepted.",
        )

    job = Job(
        id=uuid.uuid4(),
        api_key_id=api_key.id,
        filename=file.filename,
        status=JobStatus.pending,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    file_content = file.file.read()
    s3_key = storage_service.upload(file_content, str(job.id), file.filename)

    job.s3_key = s3_key
    db.commit()

    # Import here to avoid circular imports at module load
    from ..tasks.processor import process_file
    process_file.delay(str(job.id))

    db.refresh(job)
    return UploadResponse(
        job_id=job.id,
        status=job.status,
        message="File uploaded successfully. Processing started.",
    )
