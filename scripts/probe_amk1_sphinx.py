import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, "https://amk1.by/", 2)
        inp = page.locator("input.sphinxQ").first
        await inp.fill("клапанная крышка opel astra")
        await page.keyboard.press("Enter")
        await asyncio.sleep(10)
        print("url", page.url)
        data = await page.evaluate(
            """() => ({
              links: [...document.querySelectorAll('a[href]')]
                .filter(a => {
                  const h = a.href;
                  return h.includes('amk1.by') && (
                    h.includes('/product') || h.includes('/goods') ||
                    h.includes('/item') || h.includes('/catalog/') && h.split('/').length > 5
                  ) && !h.includes('oem-catalog') && !h.includes('masla');
                })
                .map(a => ({t: a.innerText.replace(/\\s+/g,' ').trim().slice(0,90), h: a.href}))
                .slice(0, 15),
              rows: document.querySelectorAll('table tr, .result-row, .search-result').length
            })"""
        )
        print("rows", data["rows"], "links", len(data["links"]))
        for l in data["links"]:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
