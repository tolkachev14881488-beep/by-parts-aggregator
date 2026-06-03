import asyncio
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    q = quote_plus("Opel Astra клапанная крышка")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        for url in [
            f"https://amk1.by/?s={q}",
            "https://amk1.by/",
        ]:
            await goto_page(page, url, 2)
            inputs = await page.evaluate(
                """() => [...document.querySelectorAll('input[type=text],input[type=search]')]
                  .map(i => ({n:i.name, ph:i.placeholder, c:i.className.slice(0,40)})).slice(0,8)"""
            )
            print("URL", page.url, "inputs", inputs)
            if "amk1.by/" == page.url or page.url.endswith("amk1.by/"):
                for sel in ['input[name="s"]', "#search", 'input[type="search"]']:
                    loc = page.locator(sel).first
                    if await loc.count():
                        await loc.fill("Opel Astra клапанная крышка")
                        await page.keyboard.press("Enter")
                        await asyncio.sleep(8)
                        print("after search", page.url)
                        n = await page.locator('a[href*="/product"], a[href*="/goods"], a[href*="/catalog/"]').count()
                        print("productish links", n)
                        break
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
