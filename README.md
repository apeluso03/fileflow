# FileFlow

![CI](https://github.com/YOUR_GITHUB_USERNAME/fileflow/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

REST API for asynchronous CSV processing. Upload a file, get a `job_id` back immediately, then poll for the result.

**Stack:** Python · FastAPI · Celery · Redis · PostgreSQL · MinIO · Docker Compose

---

## Architecture

```
Client
  │
  ▼
FastAPI  ──── stores file ──────► MinIO (S3-compatible)
  │                                      │
  ├── creates job record ──► PostgreSQL  │
  │                                      │
  └── enqueues task ──────► Redis        │
                              │          │
                              ▼          │
                         Celery Worker ◄─┘
                              │
                              └── writes result ──► PostgreSQL
```

All five services start with a single command and come up in the correct order via health-checked `depends_on` conditions.

---

## Quick Start

**Prerequisite:** Docker Desktop

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/fileflow.git
cd fileflow

# Copy env config (defaults work out of the box)
cp .env.example .env

# Start all services
make up

# Create an API key
make seed
# → prints your X-API-Key value

# Verify
curl http://localhost:8000/health
# {"status": "ok", "database": "ok", "version": "1.0.0"}
```

---

## API Reference

All endpoints except `/health` require `X-API-Key: <your-key>`.

Interactive docs available at **http://localhost:8000/docs** when the stack is running.

### POST /upload

Upload a CSV file. Returns a `job_id` immediately; processing happens in the background.

```bash
curl -X POST http://localhost:8000/upload \
  -H "X-API-Key: <key>" \
  -F "file=@data.csv"
```

```json
{
  "job_id": "bcb94a0d-84a5-4e22-8bcf-e130f061bd16",
  "status": "pending",
  "message": "File uploaded successfully. Processing started."
}
```

### GET /jobs/{job_id}

Poll for status and results.

```bash
curl http://localhost:8000/jobs/<job_id> -H "X-API-Key: <key>"
```

```json
{
  "id": "bcb94a0d-...",
  "filename": "data.csv",
  "status": "done",
  "result": {
    "row_count": 3,
    "column_names": ["name", "age", "city"],
    "null_counts": {"name": 0, "age": 1, "city": 0},
    "dtypes": {"name": "string", "age": "numeric", "city": "string"},
    "numeric_stats": {
      "age": {"min": 25.0, "max": 30.0, "mean": 27.5, "median": 27.5}
    },
    "preview": [{"name": "Alice", "age": 30.0, "city": "NYC"}]
  },
  "created_at": "2026-05-13T19:56:52",
  "updated_at": "2026-05-13T19:56:52"
}
```

**Status lifecycle:** `pending` → `processing` → `done` / `failed`

### GET /jobs

List all jobs for the authenticated API key.

```bash
curl http://localhost:8000/jobs -H "X-API-Key: <key>"
```

### DELETE /jobs/{job_id}

Delete a job record and its stored file.

```bash
curl -X DELETE http://localhost:8000/jobs/<job_id> -H "X-API-Key: <key>"
```

### GET /health

```bash
curl http://localhost:8000/health
# {"status": "ok", "database": "ok", "version": "1.0.0"}
```

---

## Running Tests

Tests run against SQLite + local filesystem — no Docker or external services needed.

```bash
pip install -r requirements.txt
make test
# or: python -m pytest --tb=short -v
```

The test suite covers authentication, upload validation, job lifecycle, result correctness, and cross-key isolation (11 tests).

---

## Design Highlights

**Decoupled storage backend.** The `StorageBackend` protocol abstracts over `LocalStorage` and `S3Storage`, letting tests run entirely on disk while production routes through MinIO (or real AWS S3) without any code changes — just an env var.

**No NaN in JSON.** pandas represents missing numerics as `NaN`, which is valid Python but invalid JSON. PostgreSQL's JSON type rejects it. The fix: round-trip through `json.loads(df.to_json(...))` — pandas' own serializer maps `NaN → null` correctly before the value ever reaches the database.

**Test isolation without mocking.** Rather than mocking the database layer, tests override the SQLAlchemy engine with an in-memory SQLite connection and set `CELERY_TASK_ALWAYS_EAGER=true` to run tasks synchronously. This catches real integration issues that pure mocks would miss.

**S3 path-style addressing.** boto3 defaults to virtual-hosted style (`bucket.host/key`), which breaks with MinIO and LocalStack. The S3 client is configured with `addressing_style: path` when a custom endpoint is present, so the same code works against AWS and any S3-compatible endpoint.

---

## Services

| Service        | Port | Notes                                  |
|----------------|------|----------------------------------------|
| API            | 8000 | FastAPI + Uvicorn                      |
| MinIO          | 9000 | S3-compatible object storage           |
| MinIO console  | 9001 | Web UI — minioadmin / minioadmin       |
| PostgreSQL     | 5432 | User: fileflow / Password: fileflow    |
| Redis          | 6379 | Celery broker + result backend         |

---

## Environment

Copy `.env.example` to `.env`. The defaults work out of the box with `docker compose up`.

| Variable             | Default                        | Description                        |
|----------------------|--------------------------------|------------------------------------|
| `DATABASE_URL`       | `postgresql://...`             | PostgreSQL connection string       |
| `STORAGE_BACKEND`    | `s3`                           | `s3` or `local`                    |
| `S3_ENDPOINT_URL`    | `http://minio:9000`            | MinIO endpoint (Docker)            |
| `S3_BUCKET`          | `fileflow-uploads`             | Bucket name (auto-created)         |
| `CELERY_BROKER_URL`  | `redis://redis:6379/0`         | Celery broker                      |
| `DEBUG`              | `true`                         | FastAPI debug mode                 |
