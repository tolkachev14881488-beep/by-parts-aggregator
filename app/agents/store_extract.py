from __future__ import annotations

import re
from urllib.parse import urljoin

from playwright.async_api import Page

from app.agents.browser import normalize_url


async def extract_armtek_products(page: Page, limit: int = 20) -> list[dict]:
    """Extract product cards from Armtek listing/search pages."""
    base = "https://armtek.by"
    rows = await page.evaluate(
        """(limit) => {
        const seen = new Set();
        const out = [];
        for (const a of document.querySelectorAll('a[href*="/product/"]')) {
          const href = a.href;
          if (!href || seen.has(href)) continue;
          const t = a.innerText.replace(/\\s+/g, ' ').trim();
          if (t.length < 8) continue;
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
                "confidence": 0.85 if row.get("price_byn") else 0.7,
            }
        )
    return offers


async def extract_davinagaz_products(page: Page, limit: int = 20) -> list[dict]:
    """DaviNaGaz ADATA search results table."""
    base = "https://davinagaz.by"
    rows = await page.evaluate(
        """(limit) => {
        const out = [];
        const trs = document.querySelectorAll(
          '.adata-table tbody tr, table.adata tbody tr, .search-page table tbody tr, [class*="adata"] tbody tr'
        );
        for (const tr of trs) {
          const text = tr.innerText.replace(/\\s+/g, ' ').trim();
          if (text.length < 15) continue;
          const link = tr.querySelector('a[href]');
          let href = link ? link.href : '';
          if (!href) {
            const onclick = tr.getAttribute('onclick') || '';
            const m = onclick.match(/art[_-]?id['":=\\s]+(\\d+)/i);
            if (m) href = '/detail/?artid=' + m[1];
          }
          const priceM = text.match(/([\\d]+[.,][\\d]{2})\\s*(?:руб|byn|р\\.?)?/i);
          const title = text.slice(0, 220);
          if (!title) continue;
          out.push({
            title,
            product_url: href || '',
            price_byn: priceM ? parseFloat(priceM[1].replace(',', '.')) : null,
          });
          if (out.length >= limit) break;
        }
        return out;
    }""",
        limit,
    )
    offers: list[dict] = []
    for row in rows or []:
        href = row.get("product_url") or ""
        if href and not href.startswith("http"):
            href = urljoin(base + "/", href.lstrip("/"))
        url = normalize_url(base, href) if href else None
        if not url and not row.get("title"):
            continue
        if not url:
            continue
        offers.append(
            {
                "title": row["title"],
                "product_url": url,
                "price_byn": row.get("price_byn"),
                "availability": "unknown",
                "delivery_hint": None,
                "confidence": 0.75,
            }
        )
    return offers


async def extract_generic_products(page: Page, base_url: str, limit: int = 15) -> list[dict]:
    from app.agents.browser import extract_offers_from_page

    return await extract_offers_from_page(page, "generic", base_url)
