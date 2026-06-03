from __future__ import annotations

import asyncio
import re

from playwright.async_api import Page

from app.config import settings


async def goto_page(page: Page, url: str, wait_sec: float = 2.0) -> None:
    await page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=settings.search_timeout_sec * 1000,
    )
    if wait_sec > 0:
        await asyncio.sleep(wait_sec)


async def dismiss_overlays(page: Page) -> None:
    for sel in (
        "project-ui-geo-dialog button",
        "button:has-text('Гомель')",
        "button:has-text('Минск')",
        "button:has-text('Понятно')",
        "button:has-text('Закрыть')",
        ".cookie-accept",
        "[aria-label='close']",
        "button.mat-dialog-close",
    ):
        loc = page.locator(sel)
        if await loc.count():
            try:
                await loc.first.click(timeout=2500)
                await asyncio.sleep(0.8)
            except Exception:
                pass

    await page.evaluate(
        """() => {
        for (const sel of [
          'project-ui-geo-dialog',
          '.cdk-overlay-container',
          '.modal-backdrop',
          '[class*="cookie-banner"]',
        ]) {
          document.querySelectorAll(sel).forEach(el => el.remove());
        }
    }"""
    )


async def fill_search(page: Page, query: str, selectors: tuple[str, ...] = ()) -> bool:
    default = (
        ".search-input__input",
        "input.fsearch-complete",
        "input.search-number-field",
        "input.sphinxQ",
        'input[type="search"]',
        'input[placeholder*="оиск"]',
        'input[placeholder*="Поиск"]',
        'input[name="q"]',
        'input[name="query"]',
        'input[name="article"]',
        "#search",
        ".search-input input",
    )
    for sel in selectors or default:
        loc = page.locator(sel)
        count = await loc.count()
        for i in range(count):
            item = loc.nth(i)
            try:
                if not await item.is_visible():
                    continue
                await item.fill(query, timeout=8000)
                await page.keyboard.press("Enter")
                await asyncio.sleep(0.5)
                return True
            except Exception:
                continue
    return False


async def wait_for_url_pattern(page: Page, pattern: str, timeout_sec: float = 20.0) -> bool:
    try:
        await page.wait_for_url(re.compile(pattern), timeout=timeout_sec * 1000)
        return True
    except Exception:
        return False


async def armtek_run_search(page: Page, query: str) -> bool:
    await dismiss_overlays(page)
    if not await fill_search(page, query, (".search-input__input",)):
        return False
    await wait_for_url_pattern(page, r"assortment|/product/", timeout_sec=18)
    await asyncio.sleep(4)
    return "product" in page.url or "assortment" in page.url


async def amk1_run_search(page: Page, query: str) -> bool:
    """AMK1: visible sphinx field → pricelist results."""
    await goto_page(page, "https://amk1.by/", wait_sec=2)
    filled = False
    for i in range(await page.locator("input.sphinxQ").count()):
        loc = page.locator("input.sphinxQ").nth(i)
        if await loc.is_visible():
            try:
                await loc.fill(query, timeout=8000)
                await page.keyboard.press("Enter")
                filled = True
                break
            except Exception:
                continue
    if not filled:
        return False
    await wait_for_url_pattern(page, r"pricelist", timeout_sec=15)
    await asyncio.sleep(5)
    return "pricelist" in page.url
