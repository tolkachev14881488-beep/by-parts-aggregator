from __future__ import annotations

import asyncio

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
    """Close geo/cookie modals that block clicks on BY store sites."""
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
        'input[type="search"]',
        'input[placeholder*="оиск"]',
        'input[placeholder*="Поиск"]',
        'input[name="q"]',
        'input[name="query"]',
        "#search",
        ".search-input input",
    )
    for sel in selectors or default:
        loc = page.locator(sel).first
        if await loc.count() == 0:
            continue
        try:
            await loc.fill(query, timeout=8000)
            await page.keyboard.press("Enter")
            await asyncio.sleep(0.3)
            return True
        except Exception:
            continue
    return False
