from app.agents.base import StoreAgent
from app.agents.runner import run_agent_search
from app.models import PartOffer, SearchRequest


class Amk1Agent(StoreAgent):
    store_id = "amk1"
    store_name = "AMK1"
    base_url = "https://amk1.by/"
    prompt_file = "amk1.md"

    async def search(self, request: SearchRequest) -> list[PartOffer]:
        return await run_agent_search(self, request)
