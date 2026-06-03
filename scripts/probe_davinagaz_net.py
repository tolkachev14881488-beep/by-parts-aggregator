import asyncio
import json
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


async def main() -> None:
    q = quote_plus("opel astra клапанная крышка")
    hits: list[str] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        def on_response(resp):
            url = resp.url
            if "davinagaz" not in url:
                return
            if any(x in url for x in ("search", "adata", "detail", "ajax", "api", "art")):
                hits.append(url[:120])

        page.on("response", on_response)
        await page.goto(f"https://davinagaz.by/search/?query={q}", wait_until="networkidle", timeout=90000)
        await asyncio.sleep(5)
        print("responses", len(hits))
        for u in hits[:25]:
            print(u)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
