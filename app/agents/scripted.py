from __future__ import annotations

import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import Page

from app.agents.base import StoreAgent
from app.agents.browser import extract_offers_from_page, normalize_url
from app.agents.page_utils import dismiss_overlays, fill_search, goto_page
from app.agents.store_extract import (
    extract_armtek_products,
    extract_davinagaz_products,
    extract_generic_products,
)
from app.models import Availability, PartOffer, SearchRequest
from app.query_parse import parse_natural_query
from app.agents.url_filter import is_plausible_price, is_product_url


def _search_queries(request: SearchRequest) -> list[str]:
    combined = f"{request.brand} {request.model} {request.year or ''} {request.part_name}".strip()
    try:
        pq = parse_natural_query(combined)
        queries = [pq.search_text(), f"{request.part_name} {request.brand} {request.model}"]
    except ValueError:
        queries = [combined, f"{request.part_name} {request.brand} {request.model}"]
    if request.year:
        queries.append(f"{request.part_name} {request.brand} {request.model} {request.year}")
    seen: set[str] = set()
    out: list[str] = []
    for q in queries:
        q = re.sub(r"\s+", " ", q).strip()
        if q and q not in seen:
            seen.add(q)
            out.append(q)
    return out


def _to_offers(raw: list[dict], store_id: str) -> list[PartOffer]:
    offers: list[PartOffer] = []
    for item in raw:
        try:
            url = str(item["product_url"])
            if not is_product_url(url, store_id):
                continue
            price = item.get("price_byn")
            if not is_plausible_price(price):
                price = None
            offers.append(
                PartOffer(
                    store=store_id,
                    title=item["title"],
                    price_byn=price,
                    availability=Availability(item.get("availability", "unknown")),
                    delivery_hint=item.get("delivery_hint"),
                    product_url=url,
                    confidence=item.get("confidence", 0.55),
                )
            )
        except Exception:
            continue
    return offers


async def search_armtek(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await goto_page(page, agent.base_url, wait_sec=2)
    await dismiss_overlays(page)

    for query in _search_queries(request):
        if not await fill_search(page, query, (".search-input__input",)):
            continue
        await asyncio.sleep(6)
        offers = _to_offers(await extract_armtek_products(page, limit=20), agent.store_id)
        if offers:
            return _filter_relevant(offers, request)[:15]

    return []


async def search_davinagaz(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await goto_page(page, agent.base_url, wait_sec=1)
    await dismiss_overlays(page)

    for query in _search_queries(request):
        if await fill_search(page, query):
            await asyncio.sleep(8)
            offers = _to_offers(await extract_davinagaz_products(page), agent.store_id)
            if not offers:
                offers = _to_offers(
                    await extract_generic_products(page, agent.base_url), agent.store_id
                )
            if offers:
                return _filter_relevant(offers, request)[:15]

        url = f"https://davinagaz.by/search/?query={quote_plus(query)}"
        await goto_page(page, url, wait_sec=8)
        offers = _to_offers(await extract_davinagaz_products(page), agent.store_id)
        if not offers:
            offers = _to_offers(
                await extract_generic_products(page, agent.base_url), agent.store_id
            )
        if offers:
            return _filter_relevant(offers, request)[:15]

    return []


async def search_amk1(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await goto_page(page, "https://amk1.by/", wait_sec=2)
    await dismiss_overlays(page)

    for query in _search_queries(request):
        if await fill_search(page, query, ('input[name="q"]', 'input[type="search"]')):
            await asyncio.sleep(6)
            offers = _to_offers(
                await extract_generic_products(page, agent.base_url), agent.store_id
            )
            if offers:
                return _filter_relevant(offers, request)[:15]

        for url in (
            f"https://amk1.by/search/?q={quote_plus(query)}",
            f"https://amk1.by/search/auto/?q={quote_plus(query)}",
        ):
            await goto_page(page, url, wait_sec=5)
            offers = _to_offers(
                await extract_generic_products(page, agent.base_url), agent.store_id
            )
            if offers:
                return _filter_relevant(offers, request)[:15]

    # catalog: brand → model
    try:
        await goto_page(page, "https://amk1.by/auto/", wait_sec=2)
        await page.get_by_text(request.brand, exact=False).first.click(timeout=8000)
        await asyncio.sleep(1)
        await page.get_by_text(request.model.replace("—", ""), exact=False).first.click(timeout=8000)
        await asyncio.sleep(2)
        if await fill_search(page, request.part_name):
            await asyncio.sleep(5)
    except Exception:
        pass

    offers = _to_offers(await extract_generic_products(page, agent.base_url), agent.store_id)
    return _filter_relevant(offers, request)[:15]


async def search_motorex(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    """Motorex: quick attempt only (site often slow)."""
    query = _search_queries(request)[0]
    base = "https://motorex.by"
    await goto_page(page, base, wait_sec=1)
    await dismiss_overlays(page)
    if await fill_search(page, query):
        await asyncio.sleep(4)
        offers = _to_offers(await extract_generic_products(page, base), agent.store_id)
        if offers:
            return _filter_relevant(offers, request)[:15]
    await goto_page(page, f"{base}/search?q={quote_plus(query)}", wait_sec=3)
    offers = _to_offers(await extract_generic_products(page, base), agent.store_id)
    return _filter_relevant(offers, request)[:15]


def _filter_relevant(offers: list[PartOffer], request: SearchRequest) -> list[PartOffer]:
    """Prefer offers mentioning brand/model/part; keep all if none match."""
    brand = request.brand.lower()
    model_tok = request.model.lower().split()
    part_toks = [t for t in request.part_name.lower().split() if len(t) > 3]

    def score(o: PartOffer) -> int:
        t = o.title.lower()
        s = 0
        if brand in t:
            s += 2
        for m in model_tok:
            if len(m) > 1 and m in t:
                s += 1
        for p in part_toks:
            if p in t:
                s += 1
        return s

    scored = [(score(o), o) for o in offers]
    if max((s for s, _ in scored), default=0) > 0:
        scored.sort(key=lambda x: -x[0])
        return [o for s, o in scored if s > 0] + [o for s, o in scored if s == 0]
    return offers
