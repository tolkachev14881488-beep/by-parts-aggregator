import pytest

from app.search_body import SearchBody


def test_from_dict_query_only():
    body = SearchBody.from_dict({"query": "опель астра g 2012 клапанная крышка"})
    req = body.to_search_request()
    assert req.brand == "Opel"


def test_from_dict_ignores_empty_brand_fields():
    body = SearchBody.from_dict(
        {
            "query": "опель астра g 2012 клапанная крышка",
            "brand": "",
            "model": "",
            "part_name": "",
        }
    )
    req = body.to_search_request()
    assert req.brand == "Opel"


def test_from_dict_requires_something():
    with pytest.raises(ValueError):
        SearchBody.from_dict({}).to_search_request()
