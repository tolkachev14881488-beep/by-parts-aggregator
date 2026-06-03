from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from app.agents.base import StoreAgent, get_all_agents
from app.cache import get_cached, set_cached
from app.config import settings
from app.models import Availability, PartOffer, SearchRequest, SearchResult, StoreError

logger = logging.getLogger(__name__)


def _sort_key(offer: PartOffer) -> tuple:
    avail_rank = 0 if offer.availability == Availability.IN_STOCK else 1
    price = offer.price_byn if offer.price_byn is not None else float("inf")
    return (avail_rank, price)


async def _search_store(agent: StoreAgent, request: SearchRequest) -> tuple[str, list[PartOffer], StoreError | None]:
    try:
        offers = await asyncio.wait_for(agent.search(request), timeout=settings.search_timeout_sec)
        return agent.store_id, offers, None
    except asyncio.TimeoutError:
        return agent.store_id, [], agent.to_error("Search timed out", "timeout")
    except Exception as exc:
        logger.exception("Store %s failed", agent.store_id)
        return agent.store_id, [], agent.to_error(str(exc), "error")


def _dedupe_offers(offers: list[PartOffer]) -> list[PartOffer]:
    seen: set[str] = set()
    unique: list[PartOffer] = []
    for o in offers:
        key = f"{o.store}|{o.product_url}|{o.title}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(o)
    return unique


async def run_search(request: SearchRequest) -> SearchResult:
    cached = get_cached(request)
    if cached:
        return cached

    agents = get_all_agents()
    concurrency = max(1, settings.store_search_concurrency)
    semaphore = asyncio.Semaphore(concurrency)

    async def _limited(agent: StoreAgent) -> tuple[str, list[PartOffer], StoreError | None]:
        async with semaphore:
            return await _search_store(agent, request)

    gathered = await asyncio.gather(*[_limited(agent) for agent in agents])

    all_offers: list[PartOffer] = []
    errors: list[StoreError] = []

    for _store_id, offers, err in gathered:
        if err:
            errors.append(err)
        if offers:
            all_offers.extend(offers)
        elif not err:
            errors.append(
                StoreError(
                    store=_store_id,
                    message="No matching parts with product links found",
                    error_type="empty",
                )
            )

    all_offers = _dedupe_offers(all_offers)
    all_offers.sort(key=_sort_key)

    if not all_offers and not any(e.error_type == "timeout" for e in errors):
        errors.append(
            StoreError(
                store="all",
                message="Ничего не найдено. Уточните марку, модель или название детали.",
                error_type="empty",
            )
        )

    result = SearchResult(
        request=request,
        results=all_offers,
        errors=errors,
        completed_at=datetime.utcnow(),
    )
    set_cached(request, result)
    return result
