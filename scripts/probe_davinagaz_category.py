import asyncio
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    word = quote_plus("клапанная крышка opel")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, f"https://davinagaz.by/category/?word={word}", 2)
        await asyncio.sleep(12)
        data = await page.evaluate(
            """() => ({
              url: location.href,
              items: [...document.querySelectorAll('.product, .item, .goods, [class*="product"], .catalog-item')]
                .slice(0,5).map(e => ({cls: e.className.slice(0,50), t: e.innerText.slice(0,100)})),
              links: [...document.querySelectorAll('a[href]')]
                .filter(a => a.href.includes('detail') || a.href.includes('/category/') && a.href.length > 40)
                .map(a => ({t: a.innerText.slice(0,60), h: a.href})).slice(0, 20),
              bodyLen: document.body.innerText.length
            })"""
        )
        print("url", data["url"], "body", data["bodyLen"])
        print("items", len(data["items"]))
        for l in data["links"][:12]:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
