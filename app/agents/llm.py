from __future__ import annotations

import json
import logging
from typing import Any

from openai import AsyncOpenAI

from app.config import settings
from app.models import AgentStepResponse, PartOffer, SearchRequest

logger = logging.getLogger(__name__)

SYSTEM_TEMPLATE = """You are a browser automation planner for auto parts stores in Belarus.
Return ONLY valid JSON matching one of these shapes:

1) Navigate: {{"kind":"actions","actions":[{{"type":"click|fill|select|press|wait","selector":"css","label":"text","value":"..."}}]}}
2) Results: {{"kind":"extract","offers":[{{"store":"...","title":"...","brand_article":null,"price_byn":12.5,"currency":"BYN","availability":"in_stock|order|unknown","delivery_hint":"...","product_url":"https://...","confidence":0.8}}]}}
3) Failure: {{"kind":"failed","reason":"..."}}

Rules:
- product_url MUST be absolute https URL to a product detail page, never a search page.
- Only include offers visible in the page snapshot; do not invent prices.
- Max 3 actions per step.
"""


class LLMPlanner:
    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None

    @property
    def enabled(self) -> bool:
        return bool(settings.llm_api_key.strip())

    def _client_instance(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=settings.llm_api_key,
                base_url=settings.llm_base_url or None,
            )
        return self._client

    async def plan_step(
        self,
        store_prompt: str,
        request: SearchRequest,
        snapshot: str,
        step: int,
    ) -> AgentStepResponse:
        if not self.enabled:
            return AgentStepResponse(kind="failed", reason="LLM_API_KEY not configured")

        user_msg = (
            f"Store instructions:\n{store_prompt}\n\n"
            f"Search: brand={request.brand}, model={request.model}, "
            f"year={request.year}, part={request.part_name}, city={request.city}\n"
            f"Step: {step}\n\nPage snapshot:\n{snapshot}"
        )

        try:
            resp = await self._client_instance().chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_TEMPLATE},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content or "{}"
            data = json.loads(raw)
            return AgentStepResponse.model_validate(data)
        except Exception as exc:
            logger.warning("LLM plan failed: %s", exc)
            return AgentStepResponse(kind="failed", reason=str(exc))


planner = LLMPlanner()


def offers_from_extracted(raw: list[dict[str, Any]], store: str, base_url: str) -> list[PartOffer]:
    from app.agents.browser import normalize_url

    offers: list[PartOffer] = []
    for item in raw:
        try:
            item.setdefault("store", store)
            item.setdefault("currency", "BYN")
            url = item.get("product_url")
            if url:
                normalized = normalize_url(base_url, str(url))
                if normalized:
                    item["product_url"] = normalized
            offers.append(PartOffer.model_validate(item))
        except Exception:
            continue
    return offers
