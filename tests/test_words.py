import pytest

from searchlight.words import to_words


@pytest.mark.parametrize("one, other", [
    ("Chairs", "chair"),             # one or several
    ("décor", "DECOR"),              # accents and capital letters
    ("48''", "48 inch"),             # the catalogue writes '', people write inch
    ('48"', "48 inches"),
    ("7qt", "7 qt"),
    ("l-shaped desk", "L shaped desk"),
    ("dirty cloths", "dirty clothes"),
    ("women’s chair", "women chair"),
])
def test_both_are_the_same(one, other):
    assert to_words(one) == to_words(other)


def test_numbers_stay_whole():
    assert to_words("4.5 cu . ft .") == ["4.5", "cu", "ft"]


def test_small_words_are_left_out():
    assert to_words("a bed for my dog") == ["bed", "dog"]


@pytest.mark.parametrize("nothing", ["", "   ", "!?", "for the"])
def test_nothing_to_search_for(nothing):
    assert to_words(nothing) == []


def test_couch_and_sofa_are_still_strangers():
    """Searching by words can't know this. Searching by meaning will."""
    assert to_words("couch") != to_words("sofa")
