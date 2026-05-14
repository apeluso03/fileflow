from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_api_key
from ..database import get_db
from ..models import ApiKey, Job
from ..schemas import JobResponse
from ..services.storage import storage_service

router = APIRouter()


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(
    db: Session = Depends(get_db),
    api_key: ApiKey = Depends(get_api_key),
):
    return (
        db.query(Job)
        .filter(Job.api_key_id == api_key.id)
        .order_by(Job.created_at.desc())
        .all()
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    api_key: ApiKey = Depends(get_api_key),
):
    job = db.query(Job).filter(Job.id == job_id, Job.api_key_id == api_key.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/jobs/{job_id}", status_code=204)
def delete_job(
    job_id: UUID,
    db: Session = Depends(get_db),
    api_key: ApiKey = Depends(get_api_key),
):
    job = db.query(Job).filter(Job.id == job_id, Job.api_key_id == api_key.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.s3_key:
        storage_service.delete(job.s3_key)

    db.delete(job)
    db.commit()
