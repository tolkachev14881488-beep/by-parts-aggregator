import pytest

from app.query_parse import parse_natural_query, parse_search_input


def test_opel_astra_g_valve_cover():
    pq = parse_natural_query("опель астра джи 2012 клапанная крышка")
    assert pq.brand == "Opel"
    assert "G" in pq.model.upper()
    assert pq.year == 2012
    assert "клапанная" in pq.part_name and "крышка" in pq.part_name
    assert "Opel" in pq.search_text() and "2012" in pq.search_text()


def test_vw_polo_brakes():
    pq = parse_natural_query("volkswagen polo тормозные колодки передние")
    assert pq.brand == "Volkswagen"
    assert pq.model.lower().startswith("polo")
    assert "колодки" in pq.part_name


def test_search_input_from_query():
    req = parse_search_input(query="рено логан 2015 масляный фильтр")
    assert req.brand == "Renault"
    assert req.part_name


def test_search_input_structured():
    req = parse_search_input(brand="Opel", model="Astra", part_name="крышка")
    assert req.brand == "Opel"


def test_empty_query_raises():
    with pytest.raises(ValueError):
        parse_natural_query("   ")
