import pytest
from pydantic import ValidationError

from app.models import AgentStepResponse, PartOffer, SearchRequest


def test_search_request():
    req = SearchRequest(brand="VW", model="Polo", part_name="колодки")
    assert req.brand == "VW"


def test_search_body_from_query():
    from app.search_body import SearchBody

    req = SearchBody.from_dict({"query": "опель астра g 2012 клапанная крышка"}).to_search_request()
    assert req.brand == "Opel"
    assert req.part_name


def test_part_offer_requires_absolute_url():
    offer = PartOffer(
        store="davinagaz",
        title="Колодки",
        product_url="https://davinagaz.by/detail/123/test/",
        price_byn=45.5,
    )
    assert str(offer.product_url).startswith("https://")

    with pytest.raises(ValidationError):
        PartOffer(store="x", title="y", product_url="/relative/path")


def test_agent_step_response_actions():
    step = AgentStepResponse.model_validate(
        {
            "kind": "actions",
            "actions": [{"type": "click", "label": "Поиск"}],
        }
    )
    assert step.kind == "actions"
    assert len(step.actions) == 1


def test_agent_step_extract():
    step = AgentStepResponse.model_validate(
        {
            "kind": "extract",
            "offers": [
                {
                    "store": "amk1",
                    "title": "Filter",
                    "product_url": "https://amk1.by/item/1",
                    "price_byn": 12.0,
                    "availability": "in_stock",
                    "confidence": 0.8,
                }
            ],
        }
    )
    assert step.kind == "extract"
    assert step.offers[0].title == "Filter"
