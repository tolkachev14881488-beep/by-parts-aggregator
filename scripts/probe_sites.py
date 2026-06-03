import asyncio
import sys
from urllib.parse import quote_plus

from playwright.async_api import async_playwright


async def probe(name: str, url: str) -> None:
    print(f"\n=== {name} ===")
    print(url)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await asyncio.sleep(4)
            print("final URL:", page.url)
            print("title:", await page.title())
            for pat in ("/detail/", "/product", "/goods/", "/item/", "catalog"):
                n = await page.locator(f'a[href*="{pat}"]').count()
                if n:
                    print(f"  links with {pat}: {n}")
                    el = page.locator(f'a[href*="{pat}"]').first
                    print("  sample:", (await el.inner_text())[:60].replace("\n", " "))
                    print("  href:", await el.get_attribute("href"))
            text = await page.locator("body").inner_text()
            print("body chars:", len(text))
            if "найден" in text.lower() or "результат" in text.lower():
                i = text.lower().find("найден")
                print("snippet:", text[max(0, i - 20) : i + 120].replace("\n", " "))
        except Exception as e:
            print("ERROR:", e)
        await browser.close()


async def main() -> None:
    q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Opel Astra клапанная крышка"
    enc = quote_plus(q)
    await probe("davinagaz", f"https://davinagaz.by/search?query={enc}")
    await probe("amk1", f"https://amk1.by/search/?q={enc}")
    await probe("armtek", f"https://armtek.by/search?q={enc}")


if __name__ == "__main__":
    asyncio.run(main())
