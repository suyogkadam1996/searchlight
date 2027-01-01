"""Typing mistakes, suggestions and filters."""

from dataclasses import replace

import pytest

from searchlight import filters
from searchlight.spelling import Speller, distance
from searchlight.suggestions import endings, suggest

SHOP_WORDS = {"light": 5000, "lamp": 3000, "fountains": 40, "metallic": 300, "room": 8000, "tables": 900, "table": 9000,
              "chair": 7000, "couch": 300, "nettie": 4, "coach": 15, "settee": 19, "bulb": 200}


@pytest.fixture(scope="module")
def speller():
    return Speller(SHOP_WORDS)


# Typing mistakes

@pytest.mark.parametrize("one, other, expected", [
    ("lamp", "lamp", 0), ("ligth", "light", 1), ("lsmp", "lamp", 1), ("chairr", "chair", 1), ("tabl", "table", 1),
    ("lamp", "table", 3)])
def test_distance(one, other, expected):
    assert distance(one, other, 2) == expected == distance(other, one, 2)


@pytest.mark.parametrize("typed, expected", [
    ("ligth bulb", "light bulb"),
    ("Foutains", "fountains"),
    ("mettalic", "metallic"),
    ("roomtables", "room tables"),     # a space is missing
    ("nettie chair", "nettie chair"),  # a rare name that the shop has is no mistake
    ("settee", "settee"),
    ("pouffe", "pouffe"),              # nothing similar: leave it to the search by meaning
    ("cuoch", "couch"),                # "coach" is as close, but too rare to be a correction
    ("lmp", "lmp"),                    # too short to be sure
    ("54 in tabel, round!", "54 in table, round!"),
    ("", ""),
])
def test_correcting(speller, typed, expected):
    assert speller.correct(typed) == expected


# Suggestions

@pytest.mark.parametrize("name, expected", [
    ("solid wood platform bed", ["bed", "platform bed", "wood platform bed", "solid wood platform bed"]),
    ("coffee table with storage", ["table", "coffee table"]),
    ("84'' velvet sofa", ["sofa", "velvet sofa"]),
    ("2 piece bed set", ["set", "bed set"]),
    ("lamp bulb4", []),
    ("", []),
])
def test_endings(name, expected):
    assert endings(name) == expected


@pytest.fixture
def some_suggestions(conn):
    conn.execute("TRUNCATE suggestions")
    for row in [("coffee table", 1200), ("wood coffee table", 120), ("coffee mug", 45), ("lamp", 300), ("100% cotton", 9)]:
        conn.execute("INSERT INTO suggestions VALUES (%s, %s)", row)
    return conn


def test_suggestions(some_suggestions, speller):
    def texts(typed):
        return [text for text, _ in suggest(some_suggestions, typed, speller)]

    assert texts("cof") == ["coffee table", "coffee mug", "wood coffee table"]
    assert texts("Coffee  T") == ["coffee table", "wood coffee table"]
    assert texts("lsmp") == ["lamp"]
    assert texts("c") == [] == texts("  ") == texts("xyz")
    assert texts("10%") == []  # % is an ordinary sign here, not "anything"
    assert texts("100%") == ["100% cotton"]


# Filters

def test_facets_of_a_product(products):
    chair = replace(products[2], kinds=("Boxes, Bins, & Baskets",), rating=4.8, ratings=40, details=(
        "color : light gray/espresso|framematerial : solid + manufactured wood|upholsterymaterial : faux leather|"
        "seatfillmaterial : cotton|style : modern & contemporary|height:39.6|upholstered : no"))
    assert filters.facets_of(chair) == {
        ("department", "Furniture"), ("kind", "Boxes, Bins, & Baskets"), ("color", "Gray"), ("color", "Brown"),
        ("material", "Wood"), ("material", "Faux leather"), ("style", "Modern"), ("rating", "4 stars and more")}


def test_color_from_the_name_only_if_it_is_missing(products):
    rug = replace(products[0], name="gray area rug", details="")
    assert ("color", "Gray") in filters.facets_of(rug)
    assert ("color", "Gray") not in filters.facets_of(replace(rug, details="color : blue"))


def test_no_ratings_is_not_four_stars(products):
    assert not {value for value in filters.facets_of(products[4]) if value[0] == "rating"}


def test_or_inside_a_filter_and_between_filters(conn):
    assert filters.allowed(conn, {}) is None
    assert filters.allowed(conn, {"color": []}) is None
    assert sorted(filters.allowed(conn, {"kind": ["Dining Chairs", "Garden Statues"]})) == [3, 5]
    assert filters.allowed(conn, {"kind": ["Dining Chairs"], "material": ["Wood"]}) == [3]
    assert filters.allowed(conn, {"kind": ["Garden Statues"], "material": ["Wood"]}) == []


def test_counting(conn):
    found = filters.count(conn, [3, 4, 5])
    assert found["material"] == [("Wood", 2)]
    assert found["department"] == [("Furniture", 2), ("Outdoor", 1)]
    assert filters.count(conn, []) == {}


def test_filters_typed_as_text(conn):
    assert filters.from_text(conn, "chair material:wood") == ("chair", {"material": ["Wood"]}, [])
    assert filters.from_text(conn, 'kind:"dining t" oak') == ("oak", {"kind": ["Dining Tables"]}, [])
    assert filters.from_text(conn, "chair color:%") == ("chair", {}, ["color:%"])
    assert filters.from_text(conn, "ratio 2:1") == ("ratio 2:1", {}, [])
