import pytest
from test_meaning import model  # noqa: F401  (a fixture)

from searchlight.search import search, second_look, together
from searchlight.second_look import half_and_half, look_again, new_order, texts_of


class StandInJudge:
    """Likes products whose text contains the favourite word."""

    def __init__(self, favourite):
        self.favourite, self.read = favourite, []

    def points(self, question, texts):
        self.read.append((question, texts))
        return [float(self.favourite in text) for text in texts]


def test_best_points_first_and_a_draw_changes_nothing():
    assert new_order([5, 6, 7, 8], [0.1, 0.9, 0.1, -3]) == [6, 5, 7, 8]
    assert new_order([], []) == []
    with pytest.raises(ValueError):
        new_order([1, 2], [0.5])


def test_half_and_half_is_more_careful():
    """The judge wants the last one on top. Half and half: better than before, but not first at once."""
    products, points = [1, 2, 3, 4, 5], [4, 3, 2, 1, 5]
    assert new_order(products, points)[0] == 5
    assert half_and_half(products, points)[0] == 1
    assert half_and_half(products, points).index(5) < 4


def test_texts_keep_the_order(conn):
    assert [text.split(".")[0] for text in texts_of(conn, [8, 3])] == ["tv stand", "oak dining chair"]


def test_the_judge_can_change_the_order_but_finds_nothing_new(conn, model):  # noqa: F811
    before = together(conn, model, "oak chair").hits
    judge = StandInJudge("table")
    after = second_look(conn, model, judge, "oak chair").hits
    assert before[0].name == "oak dining chair"
    assert "table" in after[0].name + after[0].kind or after[0].before > 1
    assert {hit.id for hit in after} == {hit.id for hit in before}
    assert before[after[0].before - 1].id == after[0].id
    assert judge.read[0][0] == "oak chair"


def test_only_the_first_ones_are_read(conn, model, monkeypatch):  # noqa: F811
    monkeypatch.setattr("searchlight.second_look.LOOKED_AT", 3)
    hits = together(conn, model, "oak dining table chair", 8).hits
    judge = StandInJudge("nothing")
    after = look_again(conn, judge, "x", hits)
    assert len(judge.read[0][1]) == 3
    assert [hit.id for hit in after] == [hit.id for hit in hits]
    assert after[3:] == hits[3:]


def test_nothing_to_judge(conn, model):  # noqa: F811
    judge = StandInJudge("x")
    assert look_again(conn, judge, "x", []) == []
    assert search(conn, model, "OR-3", judge=judge).hits[0].name == "oak dining chair"
    assert search(conn, None, "oak chair", judge=judge).hits
    assert judge.read == []


def test_the_shop_only_uses_a_judge_when_it_gets_one(conn, model):  # noqa: F811
    assert search(conn, model, "oak chair").hits[0].before is None
    assert search(conn, model, "oak chair", judge=StandInJudge("oak")).hits[0].before == 1
