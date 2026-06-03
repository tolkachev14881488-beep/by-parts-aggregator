import asyncio
from urllib.parse import quote_plus

from playwright.async_api import async_playwright

from app.agents.page_utils import dismiss_overlays, fill_search, goto_page


async def probe(name: str, fn) -> None:
    print(f"\n=== {name} ===")
    try:
        await fn()
    except Exception as e:
        print("ERR", e)


async def main() -> None:
    q = quote_plus("Opel Astra клапанная крышка")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        async def armtek():
            await goto_page(page, "https://armtek.by/", 2)
            await dismiss_overlays(page)
            await fill_search(page, "клапанная крышка opel astra", (".search-input__input",))
            await asyncio.sleep(8)
            print("URL", page.url)
            n = await page.locator('a[href*="/product/"]').count()
            print("products", n)

        async def davinagaz():
            await goto_page(page, f"https://davinagaz.by/search/?query={q}", 3)
            await asyncio.sleep(12)
            data = await page.evaluate(
                """() => ({
              url: location.href,
              trs: document.querySelectorAll('tbody tr').length,
              adata: document.querySelectorAll('[class*="adata"]').length,
              detailLinks: [...document.querySelectorAll('a')].filter(a =>
                a.href && (a.href.includes('detail') || a.href.includes('artid') || a.href.includes('art-id'))
              ).slice(0,8).map(a => ({t: a.innerText.slice(0,60), h: a.href})),
              sampleText: document.body.innerText.slice(0, 500)
            })"""
            )
            print("URL", data["url"])
            print("trs", data["trs"], "adata els", data["adata"])
            for l in data["detailLinks"]:
                print(" ", l)

        async def amk1():
            await goto_page(page, f"https://amk1.by/search/?q={q}", 3)
            await asyncio.sleep(6)
            data = await page.evaluate(
                """() => ({
              url: location.href,
              links: [...document.querySelectorAll('a[href]')].map(a => a.href)
                .filter(h => h.includes('amk1') && !h.includes('oem-catalog') && !h.includes('masla'))
                .slice(0, 15)
            })"""
            )
            print("URL", data["url"])
            for h in data["links"][:10]:
                print(" ", h)

        await probe("armtek", armtek)
        await probe("davinagaz", davinagaz)
        await probe("amk1", amk1)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
