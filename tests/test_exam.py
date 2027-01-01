import math

import pytest

from searchlight import exam
from searchlight.exam import PARTLY, RIGHT, WRONG, Question, Result, average, difference, judge, one_mark
from searchlight.search import by_words, every_word


def question(**marks):
    """question(p1=RIGHT) -> product 1 is right"""
    return Question(7, "chair", {int(name[1:]): mark for name, mark in marks.items()})


# The marks for one search

def test_the_best_possible_answer_gets_full_marks():
    result = judge(question(p1=RIGHT, p2=PARTLY, p3=WRONG), [1, 2, 3])
    assert (result.order, result.found, result.any_right) == (1, 1, 1)


def test_the_order_by_hand():
    """Partly right on place 1 (0.5), right on place 2 (1 / log2(3)). Best: 1 + 0.5 / log2(3)."""
    result = judge(question(p1=RIGHT, p2=PARTLY), [2, 1])
    assert result.order == pytest.approx((0.5 + 1 / math.log2(3)) / (1 + 0.5 / math.log2(3)))
    assert result.found == 1  # the order doesn't matter here


def test_higher_places_are_worth_more():
    marks = question(p1=RIGHT)
    orders = [judge(marks, [0] * place + [1]).order for place in range(10)]
    assert orders == sorted(orders, reverse=True) and orders[0] == 1


def test_only_the_first_ten_count():
    result = judge(question(p1=RIGHT), [*range(100, 110), 1])
    assert (result.order, result.found, result.any_right) == (0, 0, 0)


def test_ten_of_fifty_right_products_are_full_marks():
    many = Question(7, "chair", dict.fromkeys(range(50), RIGHT))
    assert judge(many, list(range(10))).found == 1
    assert judge(many, list(range(5))).found == 0.5


def test_a_product_nobody_marked_counts_as_wrong_and_is_counted():
    result = judge(question(p1=RIGHT), [99, 1])
    assert result.unmarked == 1
    assert result.order == pytest.approx(1 / math.log2(3))


def test_known_only_skips_products_nobody_marked():
    result = judge(question(p1=RIGHT, p2=WRONG), [*range(100, 112), 1, 2])
    assert (result.order, result.order_known, result.unmarked) == (0, 1, 10)


def test_no_right_product_exists():
    """Then nobody can find one. The order can still be judged if something is partly right."""
    result = judge(question(p1=PARTLY), [1])
    assert (result.order, result.found, result.any_right) == (1, None, None)
    assert judge(question(p1=WRONG), [1]).order is None


def test_nothing_found():
    assert judge(question(p1=RIGHT), []) == Result(7, 0, 0, 0, 0, 0)


@pytest.mark.parametrize("given, expected", [
    ([RIGHT], RIGHT), ([RIGHT, PARTLY, PARTLY], PARTLY), ([RIGHT, PARTLY], PARTLY), ([PARTLY, WRONG], WRONG)])
def test_products_that_were_marked_twice(given, expected):
    assert one_mark(given) == expected


# The marks for all searches together

def results(*orders):
    return [Result(number, order, None, None, 0) for number, order in enumerate(orders)]


def test_average_leaves_out_what_cannot_be_said():
    mark = average([1.0, 0.0, None])
    assert (mark.value, mark.searches) == (50, 2)
    assert average([0.5] * 10).margin == 0
    assert average([]).value == 0


def test_a_small_steady_gain_is_real_and_a_shaky_one_is_not():
    old = results(*[0.1, 0.9] * 20)
    steady = difference(results(*[0.15, 0.95] * 20), old)
    shaky = difference(results(*[0.9, 0.2] * 20), old)
    assert steady.value == pytest.approx(5) and steady.value > steady.margin
    assert shaky.value == pytest.approx(5) and shaky.value < shaky.margin


# The two halves

def test_the_halves_are_equal_and_share_nothing():
    practice, secret = exam.HALVES["practice"], exam.HALVES["secret"]
    assert len(set(practice)) == len(set(secret)) == 240
    assert not set(practice) & set(secret)


@pytest.fixture
def small_exam(conn, tmp_path):
    searches, marks = tmp_path / "query.csv", tmp_path / "label.csv"
    searches.write_text("query_id\tquery\tquery_class\n1\toak chair\tChairs\n2\tpouffe\tOttomans\n9\tsecret\t\n")
    marks.write_text("id\tquery_id\tproduct_id\tlabel\n0\t1\t3\tExact\n1\t1\t4\tPartial\n2\t1\t4\tIrrelevant\n"
                     "3\t1\t4\tPartial\n4\t2\t2\tExact\n5\t9\t1\tExact\n")
    exam.load(conn, exam.read(searches, marks, half=[1, 2]))
    return exam.questions(conn)


def test_secret_searches_never_reach_the_database(small_exam):
    assert small_exam == [Question(1, "oak chair", {3: RIGHT, 4: PARTLY}), Question(2, "pouffe", {2: RIGHT})]


def test_the_whole_way(conn, small_exam, tmp_path):
    found = exam.measure(small_exam, lambda text: [hit.id for hit in by_words(conn, text).hits])
    assert [result.any_right for result in found] == [1, 0]
    exam.save(found, tmp_path / "new" / "one.json")
    exam.save(found, tmp_path / "two.json")
    assert (tmp_path / "new" / "one.json").read_bytes() == (tmp_path / "two.json").read_bytes()


def test_the_simple_search_needs_every_word(conn):
    assert [hit.id for hit in every_word(conn, "oak table").hits] == [4]
    assert every_word(conn, "oak table").found == 1
    for nothing in ("oak pouffe", "", "the"):
        assert every_word(conn, nothing).hits == []
