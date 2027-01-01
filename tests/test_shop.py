"""The whole search box, as the customer gets it."""

import pytest
from test_meaning import model  # noqa: F401  (a fixture)
from test_second_look import StandInJudge

from searchlight.shop import Shop


@pytest.fixture
def shop(conn, model, monkeypatch):  # noqa: F811
    monkeypatch.setattr("searchlight.spelling.COMMON", 1)  # the tiny shop has only eight products
    return Shop(conn, model)


def names(answer):
    return [hit.name for hit in answer.hits]


def test_a_typing_mistake_is_corrected_and_said(shop):
    answer = shop.search("Oak Chiar")
    assert names(answer)[0] == "oak dining chair"
    assert answer.corrected == "oak chair"
    assert shop.search("Oak  Chair").corrected is None


def test_the_customer_can_insist(shop):
    answer = shop.search("oak chiar", as_typed=True)
    assert answer.corrected is None
    assert answer.unknown == ["chiar"]


def test_filters_work_before_the_best_are_chosen(shop):
    """The table is no good answer for "chair", but the best one that is left."""
    answer = shop.search("oak chair", limit=1, filters={"kind": ["Dining Tables"]})
    assert names(answer) == ["oak dining table"]
    assert answer.products == [4]


def test_filters_that_leave_nothing(shop):
    assert shop.search("oak chair", filters={"color": ["Purple"]}).hits == []


def test_filters_without_the_model(conn):
    shop = Shop(conn)
    assert names(shop.search("oak chair"))[0] == "oak dining chair"
    answer = shop.search("oak", filters={"kind": ["Dining Tables"]})
    assert names(answer) == ["oak dining table"]
    assert shop.filters(answer)["material"] == [("Wood", 1)]


def test_an_article_number_beats_everything(shop):
    answer = shop.search("OR-3", filters={"kind": ["Dining Tables"]})
    assert names(answer) == ["oak dining chair"]


def test_numbers_for_the_filters(shop):
    answer = shop.search("oak")
    assert len(answer.products) == 8  # the meaning always names all of them in this tiny shop
    assert ("Dining Chairs", 1) in shop.filters(answer)["kind"]


def test_the_judge_is_off_unless_the_shop_gets_one(shop, conn, model):  # noqa: F811
    assert shop.search("oak chair").hits[0].before is None
    judge = StandInJudge("oak")
    assert Shop(conn, model, judge).search("oak chair").hits[0].before == 1
    assert judge.read


@pytest.mark.parametrize("strange", ["", "   ", "???", "'; DROP TABLE products; --", "%", "x" * 3000])
def test_strange_input_does_no_harm(shop, strange):
    shop.search(strange)
    shop.suggest(strange)
    assert shop.conn.execute("SELECT count(*) FROM products").fetchone() == (8,)
