import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(page, "https://amk1.by/", 2)
        for i in range(await page.locator("input.sphinxQ").count()):
            loc = page.locator("input.sphinxQ").nth(i)
            if await loc.is_visible():
                await loc.fill("opel astra клапан")
                await page.keyboard.press("Enter")
                break
        await asyncio.sleep(12)
        print("url", page.url)
        links = await page.evaluate(
            r"""() => {
            const out = [];
            for (const a of document.querySelectorAll('a[href]')) {
              const h = a.href;
              if (!h.includes('amk1.by')) continue;
              if (h.includes('oem-catalog') || h.includes('masla')) continue;
              if (/\/catalog\/[^/]+\/[^/]+/.test(h) || h.includes('/product')) {
                const t = a.innerText.replace(/\s+/g,' ').trim();
                if (t.length > 5) out.push({t: t.slice(0,80), h});
              }
            }
            return out.slice(0, 12);
          }"""
        )
        print("count", len(links))
        for l in links:
            print(l)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
