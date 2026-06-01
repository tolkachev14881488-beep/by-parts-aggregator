from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.jobs import create_job, get_job
from app.models import JobCreatedResponse, JobStatus, SearchJob, SearchRequest, SearchResult
from app.orchestrator import run_search

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("LLM enabled: %s", bool(settings.llm_api_key))
    yield
    from app.agents.browser import shutdown_browser

    await shutdown_browser()


app = FastAPI(
    title="BY Parts Aggregator",
    description="AI-powered search across Belarus auto parts stores",
    version="0.1.0",
    lifespan=lifespan,
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "BY Parts API", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok", "llm_configured": bool(settings.llm_api_key)}


@app.post("/api/v1/search", response_model=SearchResult)
async def search_sync(request: SearchRequest):
    return await run_search(request)


@app.post("/api/v1/search/async", response_model=JobCreatedResponse)
async def search_async(request: SearchRequest):
    job = await create_job(request)
    return JobCreatedResponse(job_id=job.job_id, status=job.status)


@app.get("/api/v1/search/{job_id}", response_model=SearchJob)
async def get_search_job(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
