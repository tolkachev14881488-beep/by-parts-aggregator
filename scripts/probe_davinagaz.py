import asyncio
import re
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


async def main() -> None:
    q = quote_plus("Opel Astra клапанная крышка")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"https://davinagaz.by/search/?query={q}", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(6)
        data = await page.evaluate(
            """() => {
            const links = [...document.querySelectorAll('a[href]')].map(a => ({
              t: a.innerText.trim().slice(0,80),
              h: a.href
            })).filter(x => x.t.length > 2);
            const cards = [...document.querySelectorAll('[class*="product"],[class*="item"],[class*="result"],.catalog-item')].slice(0,5).map(e => e.className);
            return { links: links.slice(0,30), cards, htmlLen: document.body.innerHTML.length };
        }"""
        )
        print("cards classes", data["cards"])
        print("html len", data["htmlLen"])
        for l in data["links"]:
            if "davinagaz" in l["h"]:
                print(l["t"][:50], "->", l["h"][:90])
        # prices in page
        text = await page.inner_text("body")
        prices = re.findall(r"\d+[.,]\d{2}", text)
        print("prices found", len(prices), prices[:8])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
