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
        await asyncio.sleep(8)
        html = await page.content()
        for pat in [r"/detail/[^\"']+", r"product[_-]?id", r"adata", r"search-result"]:
            found = set(re.findall(pat, html, re.I)[:20])
            print(pat, "->", list(found)[:8], "count", len(re.findall(pat, html, re.I)))
        # adata specific
        items = await page.evaluate(
            """() => {
            const rows = document.querySelectorAll('.adata-row, .search-results .item, [data-id], .product-row');
            return [...rows].slice(0,8).map(r => ({
              cls: r.className,
              text: r.innerText.slice(0,120).replace(/\\n/g, ' | '),
              links: [...r.querySelectorAll('a')].map(a => a.href)
            }));
        }"""
        )
        print("rows", len(items))
        for it in items:
            print("---", it["cls"][:60])
            print(it["text"][:100])
            print(it["links"][:3])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
