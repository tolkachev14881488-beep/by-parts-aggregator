from __future__ import annotations

import asyncio
import logging

from playwright.async_api import Page

from app.agents.browser import (
    browser_page,
    extract_offers_from_page,
    normalize_url,
    page_snapshot,
)
from app.agents.llm import offers_from_extracted, planner
from app.agents.base import StoreAgent
from app.config import settings
from app.models import AgentAction, Availability, PartOffer, SearchRequest

logger = logging.getLogger(__name__)


async def _execute_action(page: Page, action: AgentAction, base_url: str) -> None:
    timeout = action.timeout_ms or 10_000
    if action.type == "wait":
        await asyncio.sleep(min((action.timeout_ms or 2000) / 1000, 5))
        return

    locator = None
    if action.selector:
        locator = page.locator(action.selector).first
    elif action.label:
        locator = page.get_by_text(action.label, exact=False).first

    if action.type == "click" and locator:
        await locator.click(timeout=timeout)
    elif action.type == "fill" and locator:
        await locator.fill(action.value or "", timeout=timeout)
    elif action.type == "select" and locator:
        await locator.select_option(action.value or "", timeout=timeout)
    elif action.type == "press":
        await page.keyboard.press(action.value or "Enter")
    await asyncio.sleep(0.5)


async def scripted_search(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    """Fallback search without LLM: site search + heuristic extraction."""
    from app.agents import scripted as scripted_mod

    handler = getattr(scripted_mod, f"search_{agent.store_id}", None)
    if handler:
        return await handler(page, agent, request)
    return await _generic_search(page, agent, request)


async def _generic_search(page: Page, agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    await page.goto(agent.base_url, wait_until="domcontentloaded")
    await asyncio.sleep(1)

    query = f"{request.brand} {request.model} {request.part_name}"
    search_selectors = [
        'input[type="search"]',
        'input[name*="search"]',
        'input[placeholder*="Поиск"]',
        'input[placeholder*="поиск"]',
        "#search",
        ".search-input",
    ]
    for sel in search_selectors:
        loc = page.locator(sel).first
        if await loc.count() > 0:
            try:
                await loc.fill(query)
                await page.keyboard.press("Enter")
                await page.wait_for_load_state("domcontentloaded")
                await asyncio.sleep(2)
                break
            except Exception:
                continue

    raw = await extract_offers_from_page(page, agent.store_id, agent.base_url)
    offers: list[PartOffer] = []
    for item in raw:
        try:
            offers.append(
                PartOffer(
                    store=agent.store_id,
                    title=item["title"],
                    price_byn=item.get("price_byn"),
                    availability=Availability(item.get("availability", "unknown")),
                    delivery_hint=item.get("delivery_hint"),
                    product_url=item["product_url"],
                    confidence=item.get("confidence", 0.5),
                )
            )
        except Exception:
            continue
    return offers


async def run_agent_search(agent: StoreAgent, request: SearchRequest) -> list[PartOffer]:
    store_prompt = agent.load_prompt()
    timeout = settings.search_timeout_sec

    async with browser_page() as page:
        from app.agents.page_utils import dismiss_overlays, goto_page

        await goto_page(page, agent.base_url, wait_sec=1)
        await dismiss_overlays(page)

        if not planner.enabled:
            return await scripted_search(page, agent, request)

        offers: list[PartOffer] = []
        for step in range(1, settings.max_agent_steps + 1):
            snapshot = await page_snapshot(page)
            step_resp = await planner.plan_step(store_prompt, request, snapshot, step)

            if step_resp.kind == "extract":
                offers = offers_from_extracted(
                    [o.model_dump() for o in step_resp.offers],
                    agent.store_id,
                    agent.base_url,
                )
                if offers:
                    return offers
                # try heuristic if LLM returned empty valid offers
                offers = await extract_offers_from_page(page, agent.store_id, agent.base_url)
                return _dicts_to_offers(offers, agent.store_id)

            if step_resp.kind == "failed":
                logger.info("%s LLM failed at step %s: %s", agent.store_id, step, step_resp.reason)
                break

            for action in step_resp.actions[:3]:
                try:
                    await _execute_action(page, action, agent.base_url)
                except Exception as exc:
                    logger.debug("Action failed: %s", exc)

            await asyncio.sleep(1)

        # LLM loop exhausted — scripted fallback on current page
        scripted = await scripted_search(page, agent, request)
        if scripted:
            return scripted

        raw = await extract_offers_from_page(page, agent.store_id, agent.base_url)
        return _dicts_to_offers(raw, agent.store_id)


def _dicts_to_offers(raw: list[dict], store_id: str) -> list[PartOffer]:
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
                    confidence=item.get("confidence", 0.5),
                )
            )
        except Exception:
            continue
    return offers
