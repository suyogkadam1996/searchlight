import pytest
from test_meaning import StandIn, model  # noqa: F401  (a fixture)

from searchlight.search import search, together
from searchlight.together import add_up, add_up_scores


def order(result):
    return [product for product, _ in result]


def test_found_by_both_beats_first_on_one_list():
    """3 is only second and third, but both ways know it."""
    assert order(add_up({"words": [7, 3], "meaning": [9, 8, 3]}))[0] == 3


def test_points_by_hand():
    assert dict(add_up({"words": [7, 3], "meaning": [3]})) == pytest.approx({3: 1 / 62 + 1 / 61, 7: 1 / 61})


def test_one_empty_list_changes_nothing():
    """"pouffe": words find nothing, so the order of the meaning stays."""
    assert order(add_up({"words": [], "meaning": [5, 2, 9]})) == [5, 2, 9]
    assert add_up({"words": [], "meaning": []}) == []


def test_a_way_can_have_more_to_say():
    lists = {"words": [1], "meaning": [2]}
    assert order(add_up(lists, say={"words": 2, "meaning": 1})) == [1, 2]
    assert order(add_up(lists, say={"words": 1, "meaning": 2})) == [2, 1]


def test_scores_are_stretched_before_they_are_added():
    """Points up to 24 must not drown similarities below 1."""
    lists = {"words": [(1, 24.0), (2, 23.0), (3, 4.0)], "meaning": [(2, 0.80), (3, 0.70), (1, 0.60)]}
    assert order(add_up_scores(lists)) == [2, 1, 3]
    assert add_up_scores({"words": [], "meaning": [(4, 0.7)]}) == [(4, 0)]


# With the tiny shop

def test_both_ways_help(conn, model):  # noqa: F811
    answer = together(conn, model, "oak seat")
    assert answer.hits[0].name == "oak dining chair"
    assert answer.hits[0].places["words"] >= 1 and answer.hits[0].places["meaning"] == 1


def test_an_unknown_word_is_found_by_meaning_and_still_named(conn, model):  # noqa: F811
    answer = together(conn, model, "telly")
    assert answer.hits[0].name == "tv stand"
    assert answer.hits[0].places == {"meaning": 1}
    assert answer.unknown == ["telly"]


def test_no_product_twice(conn, model):  # noqa: F811
    found = [hit.id for hit in together(conn, model, "oak dining table chair", limit=50).hits]
    assert len(found) == len(set(found)) == 8


def test_article_number_first_and_words_as_a_reserve(conn, model):  # noqa: F811
    assert [hit.name for hit in search(conn, model, "OR-3").hits] == ["oak dining chair"]
    assert search(conn, None, "oak chair").hits[0].name == "oak dining chair"  # the model is not there
    assert search(conn, StandIn(), "???").unknown == []
