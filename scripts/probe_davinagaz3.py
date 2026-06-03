import asyncio
import json
import re
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


async def main() -> None:
    q = quote_plus("клапанная крышка opel astra")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"https://davinagaz.by/search/?query={q}", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(10)
        html = await page.content()
        arts = re.findall(r"art[_-]?id[=:\"']+(\d+)", html, re.I)
        print("art ids sample", arts[:15], "total", len(arts))
        urls = re.findall(r"https://davinagaz\.by/[a-zA-Z0-9_./?=&%-]+", html)
        product_urls = [u for u in urls if "detail" in u or "catalog" in u or "artid" in u]
        print("detail urls", product_urls[:10])
        # try click first result row
        sel_candidates = [
            ".adata-table tbody tr",
            ".adata-body tr",
            "table tr",
            "[class*='adata'] tr",
        ]
        for sel in sel_candidates:
            c = await page.locator(sel).count()
            if c > 1:
                print("selector", sel, "count", c)
                text = await page.locator(sel).nth(1).inner_text()
                print("row text", text[:150].replace("\n", " | "))
                try:
                    await page.locator(sel).nth(1).click()
                    await asyncio.sleep(3)
                    print("after click URL", page.url)
                    links = await page.evaluate(
                        "() => [...document.querySelectorAll('a[href]')].map(a=>a.href).filter(h=>h.includes('detail')||h.includes('artid'))"
                    )
                    print("links after click", links[:5])
                except Exception as e:
                    print("click err", e)
                break
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
