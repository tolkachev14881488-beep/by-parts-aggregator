from app.agents.base import StoreAgent
from app.agents.runner import run_agent_search
from app.models import PartOffer, SearchRequest


class MotorexAgent(StoreAgent):
    store_id = "motorex"
    store_name = "Motorex"
    base_url = "https://motorex.by/"
    prompt_file = "motorex.md"

    async def search(self, request: SearchRequest) -> list[PartOffer]:
        return await run_agent_search(self, request)
