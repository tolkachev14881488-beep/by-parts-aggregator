from __future__ import annotations

import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import Page

from app.agents.base import StoreAgent
from app.agents.browser import extract_offers_from_page, normalize_url
from app.models import Availability, PartOffer, SearchRequest


async def _build_offers(page: Page, store_id: str, base_url: str) -> list[PartOffer]:
    raw = await extract_offers_from_page(page, store_id, base_url)
    offers: list[PartOffer] = []
    for item in raw:
        try:
            offers.append(
                PartOffer(
                    store=store_id,
                    title=item["title"],
                    price_byn=item.get("price_byn"),
                    availability=Availability(item.get("availability", "unknown")),
                    delivery_hint=item.get("delivery_hint"),
                    product_url=item["product_url"],
                    confidence=item.get("confidence", 0.55),
                )
            )
        except Exception:
            continue
    return offers


async def search_davinagaz(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    query = request.part_name.strip()
    url = f"https://davinagaz.by/search?query={quote_plus(query)}"
    await page.goto(url, wait_until="domcontentloaded")
    await asyncio.sleep(2)

    offers = await _build_offers(page, agent.store_id, agent.base_url)
    if offers:
        return offers

    # catalog path: open brand catalog
    brand_slug = request.brand.lower().replace(" ", "-")
    for path in (f"/dauto/{brand_slug}/", f"/catalog/?q={quote_plus(query)}"):
        try:
            await page.goto(agent.base_url.rstrip("/") + path, wait_until="domcontentloaded")
            await asyncio.sleep(2)
            offers = await _build_offers(page, agent.store_id, agent.base_url)
            if offers:
                return offers[:10]
        except Exception:
            continue
    return []


async def search_amk1(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    query = f"{request.part_name} {request.brand} {request.model}"
    for url in (
        f"https://amk1.by/search/?q={quote_plus(query)}",
        f"https://amk1.by/?s={quote_plus(query)}",
    ):
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(2)
            offers = await _build_offers(page, agent.store_id, agent.base_url)
            if offers:
                return offers[:10]
        except Exception:
            continue

    await page.goto("https://amk1.by/auto/", wait_until="domcontentloaded")
    await asyncio.sleep(1)
    try:
        await page.get_by_text(request.brand, exact=False).first.click(timeout=5000)
        await asyncio.sleep(1)
        await page.get_by_text(request.model, exact=False).first.click(timeout=5000)
        await asyncio.sleep(2)
    except Exception:
        pass
    return await _build_offers(page, agent.store_id, agent.base_url)


async def search_armtek(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await page.goto(agent.base_url, wait_until="domcontentloaded")
    await asyncio.sleep(1)

    query = f"{request.part_name}"
    search_inputs = page.locator(
        'input[type="search"], input[name*="search"], input[placeholder*="оиск"], .search input'
    )
    if await search_inputs.count() > 0:
        try:
            await search_inputs.first.fill(query)
            await page.keyboard.press("Enter")
            await asyncio.sleep(3)
        except Exception:
            pass

    offers = await _build_offers(page, agent.store_id, agent.base_url)
    if offers:
        return offers[:15]

    # try article-style search in URL
    slug = re.sub(r"\s+", "+", query)
    try:
        await page.goto(f"https://armtek.by/search?q={slug}", wait_until="domcontentloaded")
        await asyncio.sleep(2)
    except Exception:
        pass
    return await _build_offers(page, agent.store_id, agent.base_url)


async def search_motorex(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    query = f"{request.brand} {request.model} {request.part_name}"
    for base in ("https://motorex.by", "https://www.motorex.by"):
        for path in (f"/search?q={quote_plus(query)}", f"/?s={quote_plus(query)}"):
            try:
                await page.goto(base + path, wait_until="domcontentloaded")
                await asyncio.sleep(2)
                offers = await _build_offers(page, agent.store_id, base)
                if offers:
                    return offers[:10]
            except Exception:
                continue

    await page.goto(agent.base_url, wait_until="domcontentloaded")
    await asyncio.sleep(1)
    for sel in ('input[type="search"]', 'input[name="q"]', ".search-field"):
        loc = page.locator(sel).first
        if await loc.count() > 0:
            try:
                await loc.fill(query)
                await page.keyboard.press("Enter")
                await asyncio.sleep(2)
                break
            except Exception:
                continue

    # collect any product links on page
    links = await page.locator("a[href]").all()
    for link in links[:30]:
        href = await link.get_attribute("href")
        full = normalize_url(agent.base_url, href or "")
        if full and any(x in full for x in ("/product", "/catalog", "/goods", "/item")):
            try:
                await link.click()
                await asyncio.sleep(2)
                break
            except Exception:
                continue

    return await _build_offers(page, agent.store_id, agent.base_url)
