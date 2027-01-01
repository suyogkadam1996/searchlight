import os

import pytest
from fastapi.testclient import TestClient
from test_meaning import model  # noqa: F401  (a fixture)

from searchlight.api import create_app

DATABASE = "/searchlight_test"


@pytest.fixture
def api(conn, model, monkeypatch):  # noqa: F811
    monkeypatch.setattr("searchlight.spelling.COMMON", 1)
    with TestClient(create_app(os.environ["DATABASE_URL"].rpartition("/")[0] + DATABASE, lambda: model)) as client:
        yield client


def test_search(api):
    answer = api.get("/search", params={"q": "oak chiar", "limit": 1}).json()
    assert answer["searched_for"] == "oak chair" and answer["corrected"] and answer["by_meaning"]
    assert answer["results"] == [{"number": "OR-00003", "name": "oak dining chair", "kind": "Dining Chairs"}]
    assert answer["filters"]["material"] == {"Wood": 2}


def test_search_as_typed(api):
    assert api.get("/search", params={"q": "oak chiar", "as_typed": True}).json()["corrected"] is False


def test_filters(api):
    answer = api.get("/search", params={"q": "oak", "kind": ["dining tables", "garden"]}).json()
    assert {result["number"] for result in answer["results"]} == {"OR-00004", "OR-00005"}


@pytest.mark.parametrize("wrong", [
    {"q": "oak", "color": "loud"}, {"q": "oak", "limit": 0}, {"q": "oak", "limit": 1000}, {"q": "x" * 201}, {}])
def test_wrong_questions_get_a_clear_no(api, wrong):
    assert api.get("/search", params=wrong).status_code == 422


def test_product(api):
    assert api.get("/products/or-4").json()["description"].startswith("a table for six people")
    assert api.get("/products/OR-99999").status_code == 404
    assert api.get("/products/table").status_code == 404


def test_suggest_and_health(api):
    assert api.get("/suggest", params={"q": "zzz"}).json() == []
    assert api.get("/health").json() == {"products": 8, "by_meaning": True}


def test_the_front_page_leads_to_the_explanation(api):
    assert "Searchlight" in api.get("/").text


def test_nobody_can_change_anything(api):
    for address in ("/search?q=oak", "/products/OR-4", "/suggest?q=oak"):
        for method in ("POST", "PUT", "DELETE", "PATCH"):
            assert api.request(method, address).status_code == 405


def test_without_the_model_it_says_so(conn):
    conn.execute("TRUNCATE meanings")
    address = os.environ["DATABASE_URL"].rpartition("/")[0] + DATABASE
    with TestClient(create_app(address, lambda: pytest.fail("no model needed"))) as client:
        assert client.get("/search", params={"q": "oak chair"}).json()["by_meaning"] is False


def test_several_programs_at_once(api):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(10) as programs:
        found = list(programs.map(lambda _: api.get("/search", params={"q": "oak chair"}).json(), range(40)))
    assert all(answer == found[0] for answer in found)
