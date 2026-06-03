import asyncio
import re
from collections import Counter
from urllib.parse import quote_plus, urljoin

from playwright.async_api import async_playwright


async def dump_links(page, base: str) -> None:
    hrefs = await page.evaluate(
        """() => [...document.querySelectorAll('a[href]')].map(a => a.href).filter(h => h.startsWith('http'))"""
    )
    paths = Counter()
    for h in hrefs:
        p = h.replace(base, "").split("?")[0]
        if len(p) > 2:
            paths[p.split("/")[1] if "/" in p else p] += 1
    print("top path prefixes:", paths.most_common(12))
    products = [h for h in hrefs if re.search(r"/(detail|product|goods|item|zapchast|card)/", h, re.I)]
    print("product-like urls:", len(products))
    for u in products[:5]:
        print(" ", u[:100])


async def armtek_search(page, q: str) -> None:
    await page.goto("https://armtek.by/", wait_until="networkidle", timeout=90000)
    await asyncio.sleep(2)
    for sel in [
        'input[type="search"]',
        'input[placeholder*="оиск"]',
        'input[name="query"]',
        ".search input",
        "#search",
    ]:
        loc = page.locator(sel)
        if await loc.count() > 0:
            print("armtek search input:", sel)
            await loc.first.fill(q)
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("networkidle", timeout=60000)
            await asyncio.sleep(3)
            print("after search URL:", page.url)
            await dump_links(page, "https://armtek.by")
            return
    print("no search input found")


async def davinagaz_search(page, q: str) -> None:
    await page.goto("https://davinagaz.by/", wait_until="domcontentloaded", timeout=60000)
    await asyncio.sleep(2)
    for sel in ['input[type="search"]', 'input[name="q"]', 'input[placeholder*="оиск"]']:
        loc = page.locator(sel)
        if await loc.count() > 0:
            print("davinagaz input:", sel)
            await loc.first.fill(q)
            await page.keyboard.press("Enter")
            await asyncio.sleep(5)
            print("URL:", page.url)
            await dump_links(page, "https://davinagaz.by")
            return
    enc = quote_plus(q)
    await page.goto(f"https://davinagaz.by/search/?query={enc}", wait_until="networkidle", timeout=90000)
    await asyncio.sleep(5)
    print("search URL:", page.url)
    await dump_links(page, "https://davinagaz.by")


async def main() -> None:
    q = "Opel Astra клапанная крышка"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        print("=== ARMTEK form search ===")
        await armtek_search(page, q)
        print("\n=== DAVINAGAZ ===")
        await davinagaz_search(page, q)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
