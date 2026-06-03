"""Quick diagnostic: one store, one query."""
from __future__ import annotations

import asyncio
import sys

from app.models import SearchRequest
from app.query_parse import parse_natural_query
from app.agents.davinagaz import DavinagazAgent


async def main() -> None:
    q = sys.argv[1] if len(sys.argv) > 1 else "опель астра g 2012 клапанная крышка"
    pq = parse_natural_query(q)
    req = pq.to_search_request()
    print("Parsed:", pq.brand, pq.model, pq.year, "|", pq.part_name)
    print("Search text:", pq.search_text())

    agent = DavinagazAgent()
    print(f"Searching {agent.store_name}...")
    try:
        offers = await asyncio.wait_for(agent.search(req), timeout=120)
        print(f"Offers: {len(offers)}")
        for o in offers[:5]:
            print(f"  - {o.title[:60]} | {o.price_byn} | {o.product_url}")
    except Exception as e:
        print("ERROR:", type(e).__name__, e)
        raise


if __name__ == "__main__":
    asyncio.run(main())
