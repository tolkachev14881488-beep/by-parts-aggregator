import asyncio
from playwright.async_api import async_playwright


async def main() -> None:
    q = "Opel Astra клапанная крышка"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://armtek.by/", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(3)
        inputs = await page.evaluate(
            """() => [...document.querySelectorAll('input')].map(i => ({
              type: i.type, name: i.name, id: i.id, ph: i.placeholder, cls: i.className
            }))"""
        )
        print("inputs", inputs[:15])
        for sel in ['input[type="search"]', 'input[placeholder*="оиск"]', 'input[name="query"]', ".header-search input", "input.search"]:
            if await page.locator(sel).count():
                print("using", sel)
                await page.locator(sel).first.fill(q)
                await page.keyboard.press("Enter")
                break
        await asyncio.sleep(5)
        print("URL", page.url)
        products = await page.evaluate(
            """() => [...document.querySelectorAll('a[href*="/product/"]')].map(a => ({
              t: a.innerText.trim().slice(0,100).replace(/\\s+/g,' '),
              h: a.href
            })).filter(x => x.t.length > 5)"""
        )
        print("products", len(products))
        for p in products[:8]:
            print(p["t"][:70], p["h"][:80])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
