import math

import psycopg
import pytest

from searchlight import catalogue, index
from searchlight.index import rarity, strength
from searchlight.search import by_number, by_words as search


def names(conn, text):
    return [hit.name for hit in search(conn, text).hits]


# The three ideas of BM25

def test_a_rare_word_is_worth_more():
    assert rarity(1, 43_000) > rarity(100, 43_000) > rarity(20_000, 43_000) > 0


def test_repeating_a_word_helps_less_and_less():
    once, twice, often, endless = (strength(n, 100, 100) for n in (1, 2, 10, 10_000))
    assert once < twice < often < endless < index.REPEAT + 1
    assert twice - once > often - strength(9, 100, 100)


def test_a_word_in_a_short_text_counts_more():
    assert strength(1, 20, 100) > strength(1, 100, 100) > strength(1, 500, 100)


def test_the_formula_by_hand():
    """1 of 3 products has the word, twice, in a text of average length."""
    assert rarity(1, 3) * strength(2, 10, 10) == pytest.approx(math.log(1 + 2.5 / 1.5) * 2 * 2.2 / (2 + 1.2))


# Searching

def test_finds_the_right_product_first(conn):
    assert names(conn, "laundry hampers")[0] == "bamboo laundry hamper"
    assert names(conn, "oak chair")[0] == "oak dining chair"


def test_a_word_in_the_name_beats_the_description(conn):
    assert names(conn, "chair") == ["oak dining chair", "oak dining table"]


def test_one_word_is_enough_but_more_words_are_better(conn):
    answer = search(conn, "oak table")
    assert answer.hits[0].name == "oak dining table"
    # Also found: the bread basket "for the breakfast table", and the lamp in "Table & Floor Lamps".
    assert answer.found == 4


def test_why_shows_the_words_as_typed_and_adds_up(conn):
    hit = search(conn, "Laundry hampers, please").hits[0]
    assert set(hit.why) == {"laundry", "hampers"}
    assert hit.score == pytest.approx(sum(hit.why.values()), abs=0.001)


def test_unknown_words_are_named(conn):
    answer = search(conn, "oak pouffe")
    assert answer.unknown == ["pouffe"]
    assert answer.hits
    assert search(conn, "pouffe").hits == []


def test_a_feature_with_no_is_not_found(conn):
    assert names(conn, "wheels") == []
    assert names(conn, "lid") == ["bamboo laundry hamper"]


def test_article_number_gives_exactly_this_product(conn):
    for text in ("OR-00003", "or-3", " OR3 "):
        assert [hit.name for hit in by_number(conn, text).hits] == ["oak dining chair"]
    assert by_number(conn, "OR-99999").hits == []
    assert by_number(conn, "oak chair") is None


@pytest.mark.parametrize("strange", ["", "???", "the", "'; DROP TABLE products; --", "%", "x" * 5000])
def test_strange_input_does_no_harm(conn, strange):
    search(conn, strange)
    assert conn.execute("SELECT count(*) FROM products").fetchone() == (8,)


def test_limit(conn):
    answer = search(conn, "oak", limit=1)
    assert (len(answer.hits), answer.found) == (1, 2)


def test_the_gap_that_search_by_meaning_must_close(conn):
    """The lamp is right, but the words point to the frog with the book."""
    assert names(conn, "cosy reading corner")[0] == "reading frog garden statue"
    assert "floor lamp" not in names(conn, "cosy reading corner")


def test_a_failed_rebuild_keeps_the_old_index(conn, products):
    with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
        catalogue.save(conn, [products[0], products[0]])
    assert names(conn, "hamper") == ["bamboo laundry hamper"]
