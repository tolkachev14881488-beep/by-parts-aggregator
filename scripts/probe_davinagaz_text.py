import asyncio
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


async def main() -> None:
    q = quote_plus("клапанная крышка")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(f"https://davinagaz.by/search/?query={q}", timeout=60000)
        await asyncio.sleep(10)
        text = await page.inner_text("body")
        with open("scripts/davinagaz_body.txt", "w", encoding="utf-8") as f:
            f.write(text)
        print("saved", len(text), "chars")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
