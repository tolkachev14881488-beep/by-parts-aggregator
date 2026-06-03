import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import dismiss_overlays, fill_search, goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, "https://davinagaz.by/", 2)
        # find search inputs
        inputs = await page.evaluate(
            """() => [...document.querySelectorAll('input')].map(i => ({
              type: i.type, name: i.name, id: i.id, ph: i.placeholder, cls: i.className.slice(0,60)
            }))"""
        )
        print("inputs", inputs[:12])
        ok = await fill_search(page, "клапанная крышка opel astra")
        print("fill", ok)
        await asyncio.sleep(10)
        print("url", page.url)
        links = await page.evaluate(
            """() => [...document.querySelectorAll('a[href*="detail"],a[href*="artid"],a[href*="art-id"]')]
              .map(a => ({t: a.innerText.slice(0,50), h: a.href})).slice(0,10)"""
        )
        print("detail links", len(links))
        for l in links:
            print(l)
        # try click OPEL on catalog page
        await goto_page(page, "https://davinagaz.by/dauto/opel/", 3)
        print("opel url", page.url)
        links2 = await page.evaluate(
            """() => [...document.querySelectorAll('a[href]')]
              .filter(a => a.href.includes('opel') || a.href.includes('astra'))
              .map(a => ({t: a.innerText.slice(0,40), h: a.href})).slice(0, 15)"""
        )
        for l in links2:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
