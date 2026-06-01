from __future__ import annotations

import asyncio
from datetime import datetime

from app.models import JobStatus, SearchJob, SearchRequest
from app.orchestrator import run_search

_jobs: dict[str, SearchJob] = {}
_lock = asyncio.Lock()


async def create_job(request: SearchRequest) -> SearchJob:
    job = SearchJob(request=request)
    async with _lock:
        _jobs[job.job_id] = job
    asyncio.create_task(_execute_job(job.job_id))
    return job


async def get_job(job_id: str) -> SearchJob | None:
    async with _lock:
        return _jobs.get(job_id)


async def _execute_job(job_id: str) -> None:
    async with _lock:
        job = _jobs.get(job_id)
        if not job:
            return
        job.status = JobStatus.RUNNING
        job.updated_at = datetime.utcnow()

    try:
        result = await run_search(job.request)
        async with _lock:
            job = _jobs[job_id]
            job.result = result
            job.status = JobStatus.COMPLETED
            job.updated_at = datetime.utcnow()
    except Exception as exc:
        async with _lock:
            job = _jobs[job_id]
            job.status = JobStatus.FAILED
            job.error = str(exc)
            job.updated_at = datetime.utcnow()
