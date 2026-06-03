from __future__ import annotations

import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import Page

from app.agents.base import StoreAgent
from app.agents.page_utils import (
    amk1_run_search,
    armtek_run_search,
    dismiss_overlays,
    fill_search,
    goto_page,
)
from app.agents.store_extract import (
    extract_amk1_pricelist,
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
        queries = [
            pq.search_text(),
            f"{request.part_name} {request.brand} {request.model}",
            f"{request.brand} {request.model} {request.part_name}",
        ]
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


def _filter_relevant(offers: list[PartOffer], request: SearchRequest) -> list[PartOffer]:
    brand = request.brand.lower()
    aliases = {brand, brand.replace("-", "")}
    if brand == "opel":
        aliases.add("опель")
    model_tok = [t for t in request.model.lower().split() if len(t) > 1 and t != "—"]
    part_toks = [t for t in request.part_name.lower().split() if len(t) > 3]
    if any("клапан" in t for t in part_toks):
        part_toks.extend(["клапан", "клапанн"])
    if any("крыш" in t for t in part_toks):
        part_toks.append("крыш")

    def score(o: PartOffer) -> int:
        t = o.title.lower()
        s = 0
        for b in aliases:
            if b in t:
                s += 2
                break
        for m in model_tok:
            if m in t:
                s += 1
        for p in part_toks:
            if p in t:
                s += 2
        return s

    scored = [(score(o), o) for o in offers]
    if part_toks:
        strict = [o for s, o in scored if any(p in o.title.lower() for p in part_toks)]
        if strict:
            scored = [(s, o) for s, o in scored if o in strict]
        elif max((s for s, _ in scored), default=0) < 2:
            return []

    best = max((s for s, _ in scored), default=0)
    if best >= 2:
        return [o for s, o in scored if s >= 1][:20]
    if best >= 1:
        return [o for s, o in scored if s > 0][:20]
    return [o for _, o in scored][:20]


async def search_armtek(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await goto_page(page, agent.base_url, wait_sec=2)
    for query in _search_queries(request):
        if await armtek_run_search(page, query):
            offers = _to_offers(await extract_armtek_products(page), agent.store_id)
            if offers:
                return _filter_relevant(offers, request)
    return []


async def search_amk1(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    for query in _search_queries(request):
        if await amk1_run_search(page, query):
            offers = _to_offers(await extract_amk1_pricelist(page), agent.store_id)
            if offers:
                return _filter_relevant(offers, request)

        # direct pricelist URL fallback
        descr = quote_plus(f"{request.part_name} {request.brand} {request.model}")
        await goto_page(page, f"https://amk1.by/pricelist/?descr={descr}", wait_sec=8)
        offers = _to_offers(await extract_amk1_pricelist(page), agent.store_id)
        if offers:
            return _filter_relevant(offers, request)

    return []


async def search_davinagaz(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    for query in _search_queries(request):
        word = quote_plus(query)
        await goto_page(page, f"https://davinagaz.by/category/?word={word}", wait_sec=10)
        offers = _to_offers(await extract_davinagaz_products(page), agent.store_id)
        if offers:
            return _filter_relevant(offers, request)

        await goto_page(page, agent.base_url, wait_sec=2)
        await dismiss_overlays(page)
        if await fill_search(page, query, ("input.fsearch-complete", "input.search-number-field")):
            await asyncio.sleep(10)
            if "category" in page.url or "detail" in page.url:
                offers = _to_offers(await extract_davinagaz_products(page), agent.store_id)
                if offers:
                    return _filter_relevant(offers, request)

    return []


async def search_motorex(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    query = _search_queries(request)[0]
    base = "https://motorex.by"
    await goto_page(page, base, wait_sec=2)
    await dismiss_overlays(page)
    if await fill_search(page, query):
        await asyncio.sleep(6)
        offers = _to_offers(await extract_generic_products(page, base), agent.store_id)
        if offers:
            return _filter_relevant(offers, request)
    await goto_page(page, f"{base}/search?q={quote_plus(query)}", wait_sec=5)
    offers = _to_offers(await extract_generic_products(page, base), agent.store_id)
    return _filter_relevant(offers, request)
