import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(
            page,
            "https://amk1.by/pricelist/?descr=opel%20astra%20%D0%BA%D0%BB%D0%B0%D0%BF%D0%B0%D0%BD%D0%BD%D0%B0%D1%8F",
            2,
        )
        await asyncio.sleep(10)
        print("url", page.url)
        data = await page.evaluate(
            r"""() => {
            const rows = [...document.querySelectorAll('table tr, .pricelist tr, .result-item')];
            const links = [...document.querySelectorAll('a[href]')]
              .filter(a => a.href.includes('amk1') && !a.href.includes('pricelist'))
              .map(a => ({t: a.innerText.replace(/\s+/g,' ').trim().slice(0,80), h: a.href}))
              .slice(0, 15);
            return { rows: rows.length, text: document.body.innerText.slice(0, 400), links };
          }"""
        )
        print("rows", data["rows"])
        for l in data["links"][:10]:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
