import asyncio
from playwright.async_api import async_playwright


async def main() -> None:
    q = "Opel Astra клапанная крышка"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://armtek.by/", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(2)
        inp = page.locator(".search-input__input").first
        await inp.fill(q)
        await asyncio.sleep(0.5)
        # try search button
        for sel in [".search-input__button", "button[type='submit']", ".search-input button", "text=Найти"]:
            btn = page.locator(sel)
            if await btn.count():
                print("click", sel)
                await btn.first.click()
                break
        else:
            await page.keyboard.press("Enter")
        await asyncio.sleep(6)
        print("URL", page.url)
        products = await page.evaluate(
            """() => [...document.querySelectorAll('a[href*="/product/"]')].map(a => ({
              t: a.innerText.trim().slice(0,120).replace(/\\s+/g,' '),
              h: a.href
            })).filter(x => x.t.length > 5)"""
        )
        print("products", len(products))
        for row in products[:10]:
            if "opel" in row["t"].lower() or "astra" in row["t"].lower() or "клапан" in row["t"].lower() or "крыш" in row["t"].lower():
                print("MATCH", row)
        for row in products[:5]:
            print(row["t"][:80])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
