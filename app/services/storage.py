from pathlib import Path

from ..config import settings


class LocalStorage:
    def __init__(self, upload_dir: str):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def upload(self, content: bytes, job_id: str, filename: str) -> str:
        key = f"{job_id}/{filename}"
        dest = self.upload_dir / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        return key

    def download(self, key: str) -> bytes:
        return (self.upload_dir / key).read_bytes()

    def delete(self, key: str) -> None:
        path = self.upload_dir / key
        if path.exists():
            path.unlink()


class S3Storage:
    def __init__(self):
        import boto3
        from botocore.config import Config

        # path-style addressing is required for MinIO and other non-AWS endpoints
        s3_config = Config(s3={"addressing_style": "path"}) if settings.s3_endpoint_url else None

        self.client = boto3.client(
            "s3",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id or None,
            aws_secret_access_key=settings.aws_secret_access_key or None,
            endpoint_url=settings.s3_endpoint_url or None,
            config=s3_config,
        )
        self.bucket = settings.s3_bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:
            self.client.create_bucket(Bucket=self.bucket)

    def upload(self, content: bytes, job_id: str, filename: str) -> str:
        key = f"uploads/{job_id}/{filename}"
        self.client.put_object(Bucket=self.bucket, Key=key, Body=content)
        return key

    def download(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)


def _get_storage():
    if settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage(settings.local_upload_dir)


storage_service = _get_storage()
