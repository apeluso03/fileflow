import logging
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

from ..celery_app import celery_app
from ..database import SessionLocal
from ..models import Job, JobStatus
from ..services.csv_processor import process_csv
from ..services.storage import storage_service

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def process_file(self, job_id: str):
    db = SessionLocal()
    job = None
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            logger.error(f"Job {job_id} not found")
            return

        job.status = JobStatus.processing
        job.updated_at = _utcnow()
        db.commit()

        file_content = storage_service.download(job.s3_key)
        result = process_csv(file_content, job.filename)

        job.status = JobStatus.done
        job.result = result
        job.updated_at = _utcnow()
        db.commit()

        logger.info(f"Job {job_id} completed successfully")

    except Exception as exc:
        logger.error(f"Job {job_id} failed (attempt {self.request.retries + 1}): {exc}")

        if self.request.retries < self.max_retries:
            if job:
                job.status = JobStatus.pending
                job.updated_at = _utcnow()
                try:
                    db.commit()
                except Exception:
                    pass
            db.close()
            raise self.retry(exc=exc, countdown=30 * (2 ** self.request.retries))

        # Final failure — exhausted retries
        if job:
            job.status = JobStatus.failed
            job.result = {"error": str(exc)}
            job.updated_at = _utcnow()
            try:
                db.commit()
            except Exception:
                pass
    finally:
        db.close()
