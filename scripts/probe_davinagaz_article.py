import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, "https://davinagaz.by/", 2)
        inp = page.locator('input.fsearch-complete, input.search-number-field').first
        await inp.fill("клапанная крышка")
        await asyncio.sleep(2)
        await page.keyboard.press("Enter")
        await asyncio.sleep(12)
        print("url", page.url)
        data = await page.evaluate(
            """() => ({
              links: [...document.querySelectorAll('.ui-autocomplete a, .search-results a, a[href*="detail"]')]
                .map(a => ({t: a.innerText.slice(0,80), h: a.href})).slice(0, 15),
              autocomplete: [...document.querySelectorAll('.ui-menu-item, .autocomplete-item')]
                .map(e => e.innerText.slice(0,80)).slice(0, 10),
              trs: document.querySelectorAll('tbody tr').length
            })"""
        )
        print("autocomplete", data["autocomplete"])
        print("trs", data["trs"])
        for l in data["links"]:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
