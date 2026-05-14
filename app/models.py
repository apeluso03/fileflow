import enum
import uuid
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

from sqlalchemy import Column, DateTime, Enum, ForeignKey, JSON, String, Text, types

from .database import Base


class UUIDType(types.TypeDecorator):
    """Platform-independent UUID stored as VARCHAR(36)."""

    impl = types.String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return uuid.UUID(str(value))


class JobStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    done = "done"
    failed = "failed"


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUIDType, primary_key=True, default=uuid.uuid4)
    key = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=_utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUIDType, primary_key=True, default=uuid.uuid4)
    api_key_id = Column(UUIDType, ForeignKey("api_keys.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    s3_key = Column(Text, nullable=True)
    status = Column(Enum(JobStatus), default=JobStatus.pending, nullable=False)
    result = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
