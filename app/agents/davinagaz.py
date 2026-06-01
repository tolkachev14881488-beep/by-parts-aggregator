from app.agents.base import StoreAgent
from app.agents.runner import run_agent_search
from app.models import PartOffer, SearchRequest


class DavinagazAgent(StoreAgent):
    store_id = "davinagaz"
    store_name = "DaviNaGaz"
    base_url = "https://davinagaz.by/"
    prompt_file = "davinagaz.md"

    async def search(self, request: SearchRequest) -> list[PartOffer]:
        return await run_agent_search(self, request)
