import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, "https://amk1.by/", 2)
        for text in ("Поиск", "названию", "артикулу", "каталог"):
            try:
                await page.get_by_text(text, exact=False).first.click(timeout=3000)
                await asyncio.sleep(1)
            except Exception:
                pass
        vis = await page.evaluate(
            """() => [...document.querySelectorAll('input.sphinxQ, #article-field')]
              .map(i => ({v: i.offsetParent !== null, ph: i.placeholder}))"""
        )
        print("visible inputs", vis)
        inp = page.locator("#article-field, input.sphinxQ").filter(has=page.locator(":visible")).first
        try:
            await inp.fill("opel astra", timeout=5000)
            await page.keyboard.press("Enter")
            await asyncio.sleep(10)
            print("url", page.url)
        except Exception as e:
            print("fill err", e)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
