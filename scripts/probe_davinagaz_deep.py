import asyncio
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    q = quote_plus("клапанная крышка opel")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, f"https://davinagaz.by/search/?query={q}", 2)
        await asyncio.sleep(15)
        data = await page.evaluate(
            """() => {
          const rows = [...document.querySelectorAll('[class*="adata-row"], .adata-row, tr.adata-row, .search-item, .product-item')];
          const samples = rows.slice(0, 5).map(r => ({
            cls: r.className,
            text: r.innerText.slice(0, 150).replace(/\\n/g, '|'),
            html: r.outerHTML.slice(0, 200)
          }));
          const clicks = [...document.querySelectorAll('[onclick*="art"], [data-artid], [data-id]')].slice(0, 5).map(e => ({
            tag: e.tagName, cls: e.className, onclick: (e.getAttribute('onclick')||'').slice(0,80),
            data: e.getAttribute('data-artid') || e.getAttribute('data-id')
          }));
          const allText = document.body.innerText;
          const hasResults = /найдено|результат|артикул|производитель/i.test(allText);
          return { samples, clicks, hasResults, rowCount: rows.length,
            snippet: allText.slice(allText.indexOf('артикул') > 0 ? allText.indexOf('артикул')-20 : 0, 800) };
        }"""
        )
        print("rows", data["rowCount"], "hasResults", data["hasResults"])
        for s in data["samples"]:
            print("SAMPLE", s)
        for c in data["clicks"]:
            print("CLICK", c)
        print("SNIP", data.get("snippet", "")[:600])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
