from __future__ import annotations

import asyncio
import re
from contextlib import asynccontextmanager
from typing import AsyncIterator
from urllib.parse import urljoin, urlparse

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from app.config import settings

_playwright = None
_browser: Browser | None = None
_lock = asyncio.Lock()


async def get_browser() -> Browser:
    global _playwright, _browser
    async with _lock:
        if _browser is None:
            _playwright = await async_playwright().start()
            _browser = await _playwright.chromium.launch(headless=settings.playwright_headless)
        return _browser


async def shutdown_browser() -> None:
    global _playwright, _browser
    async with _lock:
        if _browser:
            await _browser.close()
            _browser = None
        if _playwright:
            await _playwright.stop()
            _playwright = None


@asynccontextmanager
async def browser_page() -> AsyncIterator[Page]:
    browser = await get_browser()
    context = await browser.new_context(
        locale="ru-RU",
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1280, "height": 900},
    )
    page = await context.new_page()
    page.set_default_timeout(30_000)
    try:
        yield page
    finally:
        await context.close()


async def page_snapshot(page: Page, max_links: int = 40) -> str:
    """Compact page description for LLM."""
    title = await page.title()
    url = page.url
    lines = [f"URL: {url}", f"Title: {title}", "Interactive elements:"]

    for el in await page.locator("a[href]").all()[:max_links]:
        try:
            text = (await el.inner_text()).strip().replace("\n", " ")[:80]
            href = await el.get_attribute("href")
            if text and href and not href.startswith("#") and "javascript:" not in href:
                lines.append(f'  link: "{text}" -> {href}')
        except Exception:
            continue

    for el in await page.locator("input, select, textarea, button").all()[:25]:
        try:
            tag = await el.evaluate("e => e.tagName.toLowerCase()")
            name = await el.get_attribute("name") or await el.get_attribute("id") or ""
            placeholder = await el.get_attribute("placeholder") or ""
            el_type = await el.get_attribute("type") or ""
            label = await el.get_attribute("aria-label") or ""
            text = (await el.inner_text()).strip()[:40] if tag == "button" else ""
            lines.append(
                f"  {tag}[name={name} type={el_type} placeholder={placeholder} "
                f'aria-label={label}] text="{text}"'
            )
        except Exception:
            continue

    body_text = await page.locator("body").inner_text()
    body_text = re.sub(r"\s+", " ", body_text)[:2500]
    lines.append("Visible text excerpt:")
    lines.append(body_text)
    return "\n".join(lines)


def normalize_url(base: str, href: str) -> str | None:
    if not href:
        return None
    href = href.strip()
    if href.startswith("javascript:") or href.startswith("mailto:"):
        return None
    full = urljoin(base, href)
    parsed = urlparse(full)
    if parsed.scheme not in ("http", "https"):
        return None
    return full


async def extract_product_links(page: Page, base_url: str, limit: int = 15) -> list[dict[str, str]]:
    """Heuristic extraction of product-like links from listing pages."""
    base_host = urlparse(base_url).netloc
    items: list[dict[str, str]] = []
    seen: set[str] = set()

    patterns = (
        r"/detail/",
        r"/product",
        r"/goods/",
        r"/item/",
        r"/catalog/.+/",
        r"/zapchast",
    )

    for el in await page.locator("a[href]").all():
        if len(items) >= limit:
            break
        try:
            href = await el.get_attribute("href")
            full = normalize_url(base_url, href or "")
            if not full or urlparse(full).netloc != base_host:
                continue
            if full in seen:
                continue
            path = urlparse(full).path.lower()
            if not any(re.search(p, path) for p in patterns) and "/detail/" not in path:
                if not re.search(r"/[a-z0-9_-]{3,}/[a-z0-9_-]+", path):
                    continue
            text = (await el.inner_text()).strip().replace("\n", " ")
            if len(text) < 3:
                continue
            seen.add(full)
            items.append({"title": text[:200], "product_url": full})
        except Exception:
            continue
    return items


async def extract_offers_from_page(page: Page, store: str, base_url: str) -> list[dict]:
    """Parse visible product cards with price hints."""
    offers: list[dict] = []
    links = await extract_product_links(page, base_url)

    body = await page.locator("body").inner_text()
    price_re = re.compile(r"(\d+[.,]\d{2})\s*(?:руб|byn|р\.|BYN)?", re.I)

    for item in links:
        title = item["title"]
        price = None
        window = body
        idx = body.find(title[:30]) if len(title) >= 5 else -1
        if idx >= 0:
            window = body[max(0, idx - 50) : idx + 200]
        m = price_re.search(window)
        if m:
            price = float(m.group(1).replace(",", "."))

        availability = "unknown"
        low = window.lower()
        if any(x in low for x in ("в наличии", "на складе", "есть")):
            availability = "in_stock"
        elif any(x in low for x in ("под заказ", "ожидани", "нет в наличии")):
            availability = "order"

        delivery = None
        for hint in ("доставк", "завтра", "день", "срок"):
            if hint in low:
                snippet = window[low.find(hint) : low.find(hint) + 80]
                delivery = snippet.strip()
                break

        offers.append(
            {
                "store": store,
                "title": title,
                "price_byn": price,
                "availability": availability,
                "delivery_hint": delivery,
                "product_url": item["product_url"],
                "confidence": 0.6 if price else 0.45,
            }
        )
    return offers
