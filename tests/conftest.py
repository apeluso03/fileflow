import os
import secrets
import shutil

# Must be set before any app module is imported — settings and engine are
# created at import time, so these override the Docker .env values.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["STORAGE_BACKEND"] = "local"
os.environ["LOCAL_UPLOAD_DIR"] = "./test_uploads"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"
os.environ["CELERY_BROKER_URL"] = "redis://localhost:6379/0"
os.environ["CELERY_RESULT_BACKEND"] = "redis://localhost:6379/0"

import pytest
from fastapi.testclient import TestClient

from app.celery_app import celery_app as _celery_app
from app.database import Base, get_db, engine as _engine
from app.main import app
from app.models import ApiKey
from sqlalchemy.orm import sessionmaker

_celery_app.conf.update(task_always_eager=True, task_eager_propagates=True)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=_engine)
    yield
    Base.metadata.drop_all(bind=_engine)
    _engine.dispose()  # release SQLite file handle before deletion (required on Windows)
    try:
        if os.path.exists("./test.db"):
            os.remove("./test.db")
    except PermissionError:
        pass  # Windows may still hold the handle; next run will overwrite it
    if os.path.exists("./test_uploads"):
        shutil.rmtree("./test_uploads", ignore_errors=True)


@pytest.fixture
def db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture
def api_key_str(db):
    key = secrets.token_hex(32)
    db.add(ApiKey(key=key, name="test"))
    db.commit()
    return key


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers(api_key_str):
    return {"X-API-Key": api_key_str}
