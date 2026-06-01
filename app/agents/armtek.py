from app.agents.base import StoreAgent
from app.agents.runner import run_agent_search
from app.models import PartOffer, SearchRequest


class ArmtekAgent(StoreAgent):
    store_id = "armtek"
    store_name = "Армтек"
    base_url = "https://armtek.by/"
    prompt_file = "armtek.md"

    async def search(self, request: SearchRequest) -> list[PartOffer]:
        return await run_agent_search(self, request)
