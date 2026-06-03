import asyncio
from playwright.async_api import async_playwright


async def dismiss_overlays(page) -> None:
    for sel in [
        "project-ui-geo-dialog button",
        ".geo-control__click-area",
        "button:has-text('Гомель')",
        "button:has-text('Минск')",
        "[aria-label='close']",
        ".modal button.close",
        "button.mat-dialog-close",
    ]:
        loc = page.locator(sel)
        if await loc.count():
            try:
                await loc.first.click(timeout=3000)
                await asyncio.sleep(1)
                print("dismissed via", sel)
                return
            except Exception:
                pass
    # force-remove geo overlay via JS
    await page.evaluate(
        """() => {
        document.querySelectorAll('project-ui-geo-dialog,.cdk-overlay-container').forEach(e => e.remove());
    }"""
    )
    print("removed overlays via JS")


async def main() -> None:
    q = "клапанная крышка opel astra"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto("https://armtek.by/", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(2)
        await dismiss_overlays(page)
        await page.locator(".search-input__input").first.fill(q)
        await page.keyboard.press("Enter")
        await asyncio.sleep(8)
        print("URL", page.url)
        products = await page.evaluate(
            """() => [...document.querySelectorAll('a[href*="/product/"]')].map(a => ({
              t: a.innerText.trim().replace(/\\s+/g,' ').slice(0,150),
              h: a.href
            })).filter(x => x.t.length > 8)"""
        )
        print("count", len(products))
        for row in products[:15]:
            low = row["t"].lower()
            if any(x in low for x in ("opel", "астра", "astra", "клапан", "крыш", "cover")):
                print(">>", row["t"][:90], row["h"][:70])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
