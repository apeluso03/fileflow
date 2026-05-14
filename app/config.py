from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    # Database
    database_url: str = "sqlite:///./fileflow.db"

    # Storage
    storage_backend: str = "local"  # "local" or "s3"
    local_upload_dir: str = "./uploads"

    # AWS / S3 (Phase 3+)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket: str = "fileflow-uploads"
    s3_endpoint_url: str = ""  # LocalStack: http://localhost:4566

    # Celery / Redis (Phase 2+)
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    celery_task_always_eager: bool = False

    # App
    debug: bool = True



settings = Settings()
