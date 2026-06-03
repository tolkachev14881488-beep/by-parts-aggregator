from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from app.config import settings
from app.models import SearchRequest, SearchResult

_memory: dict[str, tuple[float, SearchResult]] = {}
_redis_client: Any | None = None


def _cache_key(request: SearchRequest) -> str:
    raw = f"v3|{request.brand}|{request.model}|{request.year}|{request.part_name}|{request.city}"
    return "search:" + hashlib.sha256(raw.encode()).hexdigest()


def _get_redis():
    global _redis_client
    if _redis_client is None:
        import redis

        _redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


def get_cached(request: SearchRequest) -> SearchResult | None:
    key = _cache_key(request)
    if settings.use_redis:
        try:
            data = _get_redis().get(key)
            if data:
                result = SearchResult.model_validate_json(data)
                result.cached = True
                return result
        except Exception:
            pass

    entry = _memory.get(key)
    if not entry:
        return None
    expires_at, result = entry
    if time.time() > expires_at:
        del _memory[key]
        return None
    result.cached = True
    return result


def set_cached(request: SearchRequest, result: SearchResult) -> None:
    if not result.results:
        return
    key = _cache_key(request)
    result.cached = False
    payload = result.model_dump_json()

    if settings.use_redis:
        try:
            _get_redis().setex(key, settings.cache_ttl_sec, payload)
            return
        except Exception:
            pass

    _memory[key] = (time.time() + settings.cache_ttl_sec, SearchResult.model_validate_json(payload))
