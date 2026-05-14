from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import create_tables
from .routers import health, jobs, upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="FileFlow",
    description="File Upload & Processing API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router, tags=["Health"])
app.include_router(upload.router, tags=["Upload"])
app.include_router(jobs.router, tags=["Jobs"])
