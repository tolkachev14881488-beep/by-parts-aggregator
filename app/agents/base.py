from __future__ import annotations

import abc
from pathlib import Path

from app.models import PartOffer, SearchRequest, StoreError


PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"


class StoreAgent(abc.ABC):
    store_id: str
    store_name: str
    base_url: str
    prompt_file: str

    @abc.abstractmethod
    async def search(self, request: SearchRequest) -> list[PartOffer]:
        ...

    def load_prompt(self) -> str:
        path = PROMPTS_DIR / self.prompt_file
        if path.exists():
            return path.read_text(encoding="utf-8")
        return f"Search parts on {self.base_url} for the given car and part name."

    def to_error(self, message: str, error_type: str | None = None) -> StoreError:
        return StoreError(store=self.store_id, message=message, error_type=error_type)


def get_all_agents() -> list[StoreAgent]:
    from app.agents.armtek import ArmtekAgent
    from app.agents.amk1 import Amk1Agent
    from app.agents.davinagaz import DavinagazAgent
    from app.agents.motorex import MotorexAgent

    # Reliable stores first (Armtek + AMK1 pricelist)
    return [
        ArmtekAgent(),
        Amk1Agent(),
        DavinagazAgent(),
        MotorexAgent(),
    ]
