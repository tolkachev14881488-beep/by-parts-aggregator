from __future__ import annotations

import re
from urllib.parse import urljoin

from playwright.async_api import Page

from app.agents.browser import normalize_url


async def extract_armtek_products(page: Page, limit: int = 25) -> list[dict]:
    base = "https://armtek.by"
    rows = await page.evaluate(
        """(limit) => {
        const seen = new Set();
        const out = [];
        for (const a of document.querySelectorAll('a[href*="/product/"]')) {
          const href = a.href.split('?')[0];
          if (!href || seen.has(href)) continue;
          const t = a.innerText.replace(/\\s+/g, ' ').trim();
          if (t.length < 10) continue;
          seen.add(href);
          const m = t.match(/([\\d]+[.,][\\d]{2})\\s*(?:p\\.?|руб|byn|р\\.)/i)
            || t.match(/([\\d]+[.,][\\d]{2})/);
          out.push({
            title: t.slice(0, 220),
            product_url: href,
            price_byn: m ? parseFloat(m[1].replace(',', '.')) : null,
          });
          if (out.length >= limit) break;
        }
        return out;
    }""",
        limit,
    )
    return _rows_to_offers(rows, base, default_conf=0.85)


async def extract_amk1_pricelist(page: Page, limit: int = 25) -> list[dict]:
    base = "https://amk1.by"
    rows = await page.evaluate(
        """(limit) => {
        const out = [];
        const seen = new Set();
        for (const tr of document.querySelectorAll('table tr')) {
          const text = tr.innerText.replace(/\\s+/g, ' ').trim();
          if (text.length < 25) continue;
          const link = tr.querySelector('a[href*="/pricelist/"]');
          if (!link) continue;
          const href = link.href.split('?')[0];
          if (!href || seen.has(href) || !/\\/pricelist\\/[^/]+\\/[^/]+/.test(href)) continue;
          seen.add(href);
          const priceM = text.match(/([\\d]+[.,][\\d]{2})\\s*(?:руб|byn|р\\.?)/i);
          const title = text.replace(/\\s*::\\s*/, ' — ').slice(0, 220);
          out.push({
            title,
            product_url: href,
            price_byn: priceM ? parseFloat(priceM[1].replace(',', '.')) : null,
          });
          if (out.length >= limit) break;
        }
        return out;
    }""",
        limit,
    )
    return _rows_to_offers(rows, base, default_conf=0.8)


async def extract_davinagaz_products(page: Page, limit: int = 20) -> list[dict]:
    base = "https://davinagaz.by"
    rows = await page.evaluate(
        """(limit) => {
        const out = [];
        const seen = new Set();
        for (const a of document.querySelectorAll('a[href]')) {
          const href = a.href;
          if (!href || seen.has(href)) continue;
          if (!href.includes('detail') && !(/\\/category\\/[^/]+-\\d+/.test(href))) continue;
          const t = a.innerText.replace(/\\s+/g, ' ').trim();
          if (t.length < 8) continue;
          seen.add(href);
          out.push({ title: t.slice(0, 220), product_url: href, price_byn: null });
          if (out.length >= limit) break;
        }
        return out;
    }""",
        limit,
    )
    return _rows_to_offers(rows, base, default_conf=0.65)


async def extract_generic_products(page: Page, base_url: str, limit: int = 15) -> list[dict]:
    from app.agents.browser import extract_offers_from_page

    return await extract_offers_from_page(page, "generic", base_url)


def _rows_to_offers(rows: list | None, base: str, default_conf: float) -> list[dict]:
    offers: list[dict] = []
    for row in rows or []:
        url = normalize_url(base, row.get("product_url", ""))
        if not url:
            continue
        offers.append(
            {
                "title": row["title"],
                "product_url": url,
                "price_byn": row.get("price_byn"),
                "availability": "unknown",
                "delivery_hint": None,
                "confidence": default_conf if row.get("price_byn") else default_conf - 0.1,
            }
        )
    return offers
