import asyncio

from playwright.async_api import async_playwright

from app.agents.page_utils import goto_page


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await goto_page(
            page,
            "https://amk1.by/pricelist/?descr=opel%20astra%20%D0%BA%D0%BB%D0%B0%D0%BF%D0%B0%D0%BD%D0%BD%D0%B0%D1%8F",
            2,
        )
        await asyncio.sleep(8)
        rows = await page.evaluate(
            r"""() => {
            const out = [];
            for (const tr of document.querySelectorAll('table tbody tr, table tr')) {
              const text = tr.innerText.replace(/\s+/g, ' ').trim();
              if (text.length < 20) continue;
              const link = tr.querySelector('a[href]');
              out.push({
                text: text.slice(0, 150),
                href: link ? link.href : '',
                onclick: (tr.getAttribute('onclick') || '').slice(0, 60)
              });
              if (out.length >= 8) break;
            }
            return out;
          }"""
        )
        for r in rows:
            print("---")
            print(r["text"][:120])
            print(r["href"][:80] if r["href"] else r["onclick"])
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
