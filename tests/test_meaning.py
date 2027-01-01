import pytest

from searchlight import meaning
from searchlight.search import by_meaning, by_number, by_words

# What the stand-in knows about the world: each group is one meaning.
GROUPS = [{"hamper", "laundry", "dirty", "clothes"}, {"bread", "basket", "breakfast"}, {"chair", "seat"},
          {"table", "desk"}, {"garden", "frog", "statue"}, {"lamp", "light", "reading", "cosy"},
          {"wall", "décor"}, {"tv", "television", "telly"}]


class StandIn:
    """A tiny model for the tests: counts the words of each group. No download, always the same."""
    name = "stand-in"

    def __init__(self):
        self.read = []

    def products(self, texts):
        self.read += texts
        return [self.question(text) for text in texts]

    def question(self, text):
        words = text.lower().replace(".", " ").split()
        return [sum(word in group for word in words) for group in GROUPS] + [0.01] + [0.0] * (383 - len(GROUPS))


@pytest.fixture
def model(conn):
    conn.execute("TRUNCATE meanings")
    model = StandIn()
    assert list(meaning.build(conn, lambda: model, model.name, meaning.RECIPE)) == [(8, 8)]
    return model


def names(answer):
    return [hit.name for hit in answer.hits]


def test_finds_a_product_without_a_common_word(conn, model):
    assert by_words(conn, "telly").hits == []
    assert names(by_meaning(conn, model, "telly"))[0] == "tv stand"


def test_most_similar_first(conn, model):
    answer = by_meaning(conn, model, "cosy light", limit=3)
    assert answer.hits[0].name == "floor lamp"
    scores = [hit.score for hit in answer.hits]
    assert len(scores) == 3 and scores == sorted(scores, reverse=True) and 0 <= scores[0] <= 1.0001


def test_nothing_typed(conn, model):
    assert by_meaning(conn, model, "  ").hits == []


def test_article_numbers_never_reach_the_model(conn, model):
    assert names(by_number(conn, "OR-00003")) == ["oak dining chair"]
    assert by_number(conn, "OR-99999").hits == []
    assert by_number(conn, "3 chairs") is None


def test_second_build_has_nothing_to_do(conn, model):
    def must_not_load():
        raise AssertionError("the model was loaded without need")
    assert list(meaning.build(conn, must_not_load, model.name, meaning.RECIPE)) == []
    assert meaning.ready(conn)


def test_an_interrupted_build_goes_on(conn, monkeypatch):
    conn.execute("TRUNCATE meanings")
    monkeypatch.setattr(meaning, "PORTION", 3)
    first, second = StandIn(), StandIn()
    build = meaning.build(conn, lambda: first, "stand-in", meaning.RECIPE)
    assert next(build) == (3, 8)
    build.close()  # Ctrl+C
    assert not meaning.ready(conn)
    assert list(meaning.build(conn, lambda: second, "stand-in", meaning.RECIPE)) == [(3, 5), (5, 5)]
    assert meaning.ready(conn)
    assert len(first.read) + len(second.read) == 8  # no product twice


def test_only_a_changed_product_is_done_again(conn, model):
    model.read.clear()
    with conn.transaction(force_rollback=True):
        conn.execute("UPDATE products SET name = 'oak garden chair' WHERE id = 3")
        list(meaning.build(conn, lambda: model, model.name, meaning.RECIPE))
        assert len(model.read) == 1 and model.read[0].startswith("oak garden chair")


def test_another_model_means_everything_again(conn, model):
    assert len(meaning.missing(conn, "another model", meaning.RECIPE)) == 8


def test_a_product_that_is_gone_disappears(conn, model):
    with conn.transaction(force_rollback=True):
        conn.execute("DELETE FROM products WHERE id = 8")
        list(meaning.build(conn, lambda: model, model.name, meaning.RECIPE))
        assert conn.execute("SELECT count(*) FROM meanings").fetchone() == (7,)


def test_recipes():
    assert meaning.RECIPES["name"]("bed", "Beds", "soft") == "bed. Beds"
    assert meaning.RECIPES["text"]("bed", "", "") == "bed"
    assert len(meaning.RECIPES["text"]("bed", "Beds", "x" * 5000)) < 320
