from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.jobs import create_job, get_job
from app.models import JobCreatedResponse, SearchJob, SearchResult
from app.orchestrator import run_search
from app.query_parse import parse_natural_query
from app.search_body import SearchBody

API_VERSION = "2"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("API v%s | LLM enabled: %s", API_VERSION, bool(settings.llm_api_key))
    yield
    from app.agents.browser import shutdown_browser

    await shutdown_browser()


app = FastAPI(
    title="Vibe Parts",
    description="Поиск автозапчастей в Беларуси — Армтек, DaviNaGaz, AMK1, Motorex",
    version="0.2.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    messages: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", ()) if x != "body")
        msg = err.get("msg", "")
        if msg == "Field required":
            messages.append(f"Не заполнено поле: {loc or 'запрос'}")
        else:
            messages.append(f"{loc}: {msg}" if loc else msg)
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages) or "Неверный запрос"})


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(
            index_path,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
    return {"message": "BY Parts API", "docs": "/docs"}


@app.get("/health")
async def health():
    pw_ok = False
    try:
        from app.agents.browser import get_browser

        browser = await get_browser()
        pw_ok = browser is not None
    except Exception:
        pw_ok = False
    return {
        "status": "ok",
        "api_version": API_VERSION,
        "accepts_query_field": True,
        "llm_configured": bool(settings.llm_api_key),
        "playwright_ready": pw_ok,
    }


async def _read_search_body(request: Request) -> SearchBody:
    try:
        data = await request.json()
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    return SearchBody.from_dict(data)


@app.post("/api/v1/parse-query")
async def parse_query(request: Request):
    """Разбор запроса одной строкой — для подсказки в UI."""
    body = await _read_search_body(request)
    if not body.query:
        return {"parsed": False, "message": "Укажите поле query"}
    pq = parse_natural_query(body.query, city=body.city)
    return {
        "parsed": True,
        "brand": pq.brand,
        "model": pq.model,
        "year": pq.year,
        "part_name": pq.part_name,
        "search_text": pq.search_text(),
    }


@app.post("/api/v1/search", response_model=SearchResult)
async def search_sync(request: Request):
    body = await _read_search_body(request)
    try:
        return await run_search(body.to_search_request())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/search/async", response_model=JobCreatedResponse)
async def search_async(request: Request):
    body = await _read_search_body(request)
    try:
        job = await create_job(body.to_search_request())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return JobCreatedResponse(job_id=job.job_id, status=job.status)


@app.get("/api/v1/search/{job_id}", response_model=SearchJob)
async def get_search_job(job_id: str):
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
