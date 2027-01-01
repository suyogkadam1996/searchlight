"""Filters: "only gray", "only metal", "4 stars and more" (search engines call them facets).

The catalogue has 4,686 different colors, such as "light gray/espresso". Nobody can choose from that, so
every product is sorted into a few simple groups. A product can be in several: gray fabric on metal legs.
"""

import re
from collections.abc import Iterable, Mapping

import psycopg

from searchlight.catalogue import Product
from searchlight.words import plain

FACETS = ("department", "kind", "color", "material", "style", "rating")

_COLORS = {
    "White": "white", "Black": "black ebony", "Gray": "gray grey charcoal slate graphite",
    "Brown": "brown espresso walnut chocolate oak cherry mahogany chestnut cappuccino coffee tan taupe",
    "Beige": "beige ivory cream sand linen", "Blue": "blue navy teal turquoise aqua indigo", "Green": "green sage olive mint",
    "Red": "red burgundy maroon", "Pink": "pink blush rose", "Yellow": "yellow mustard", "Orange": "orange rust terracotta",
    "Purple": "purple lavender plum violet", "Gold": "gold golden brass", "Silver": "silver chrome nickel stainless",
    "Clear": "clear transparent",
}
_MATERIALS = {
    "Metal": "metal steel iron aluminum aluminium brass zinc chrome copper bronze",
    "Wood": "wood hardwood mdf plywood pine oak birch acacia teak walnut rubberwood",
    "Glass": "glass mirrored", "Plastic": "plastic acrylic resin vinyl pvc melamine",
    "Fabric": "fabric polyester cotton linen velvet wool microfiber chenille",
    "Leather": "leather", "Stone & ceramic": "stone marble granite concrete ceramic porcelain stoneware",
    "Rattan & wicker": "rattan wicker",
}
_STYLES = {
    "Modern": "modern contemporary", "Traditional": "traditional", "Farmhouse": "farmhouse", "Rustic": "rustic lodge",
    "Industrial": "industrial", "Coastal": "coastal beach nautical", "Glam": "glam", "Boho": "boho bohemian",
}


def _by_word(groups: Mapping[str, str]) -> dict[str, str]:
    return {word: group for group, words in groups.items() for word in words.split()}


_COLOR, _MATERIAL, _STYLE = _by_word(_COLORS), _by_word(_MATERIALS), _by_word(_STYLES)
_COLOR_FIELDS = {"color", "upholsterycolor", "finish", "topcolor", "basecolor"}
_STYLE_FIELDS = {"style", "dsprimaryproductstyle"}


def _groups(text: str, groups: Mapping[str, str]) -> set[str]:
    return {groups[word] for word in re.findall("[a-z]+", text) if word in groups}


def facets_of(product: Product) -> set[tuple[str, str]]:
    """Everything one product can be filtered by."""
    found = {("department", product.department)}
    found |= {("kind", kind) for kind in product.kinds}
    colors, materials, styles = set(), set(), set()
    for detail in plain(product.details).split("|"):
        name, _, value = (part.strip() for part in detail.partition(":"))
        if name in _COLOR_FIELDS:
            colors |= _groups(value, _COLOR)
        elif name in _STYLE_FIELDS:
            styles |= _groups(value, _STYLE)
        elif name.endswith("material") and "fill" not in name:
            # Faux leather isn't leather, and somebody who wants real leather must not be misled.
            materials |= {"Faux leather"} if "faux leather" in value else _groups(value, _MATERIAL)
    # Rugs, for example, often have their color only in the name: "gray area rug".
    colors = colors or _groups(plain(product.name), _COLOR)
    found |= {("color", c) for c in colors} | {("material", m) for m in materials} | {("style", s) for s in styles}
    if product.ratings and product.rating and product.rating >= 4:
        found.add(("rating", "4 stars and more"))
    return found


def build(conn: psycopg.Connection, products: Iterable[Product]) -> None:
    conn.execute("TRUNCATE product_facets")
    with conn.cursor().copy("COPY product_facets (product, facet, value) FROM STDIN") as copy:
        for product in products:
            for facet, value in sorted(facets_of(product)):
                copy.write_row((product.id, facet, value))


def allowed(conn: psycopg.Connection, chosen: Mapping[str, list[str]]) -> list[int] | None:
    """The products that fit the filters. None = no filter was chosen.

    Two values of one filter mean "or" (gray or blue); two filters mean "and" (gray and metal).
    """
    chosen = {facet: values for facet, values in chosen.items() if values}
    if not chosen:
        return None
    parts, values = [], []
    for facet, wanted in chosen.items():
        parts.append("SELECT product FROM product_facets WHERE facet = %s AND value = ANY(%s)")
        values += [facet, wanted]
    return [product for product, in conn.execute(" INTERSECT ".join(parts), values)]


def count(conn: psycopg.Connection, products: list[int], most: int = 8) -> dict[str, list[tuple[str, int]]]:
    """For a list of results: how many are gray, how many are made of metal, ..."""
    found: dict[str, list[tuple[str, int]]] = {facet: [] for facet in FACETS}
    for facet, value, number in conn.execute("""
            SELECT facet, value, count(*)::int FROM product_facets WHERE product = ANY(%s)
            GROUP BY facet, value ORDER BY count(*) DESC, value""", (products,)):
        if len(found[facet]) < most:
            found[facet].append((value, number))
    return {facet: values for facet, values in found.items() if values}


_TYPED = re.compile(r"\b(" + "|".join(FACETS) + r")[:=](\"[^\"]+\"|\S+)", re.IGNORECASE)


def understand(conn: psycopg.Connection, typed: Mapping[str, list[str]]) -> tuple[dict[str, list[str]], list[str]]:
    """{'color': ['gra']} -> ({'color': ['Gray']}, []). Small letters and the beginning are enough."""
    chosen: dict[str, list[str]] = {}
    unknown = []
    for facet, values in typed.items():
        for value in values:
            start = re.sub(r"([%_\\])", r"\\\1", value)
            row = conn.execute("""
                SELECT value FROM product_facets WHERE facet = %s AND value ILIKE %s
                GROUP BY value ORDER BY lower(value) <> lower(%s), count(*) DESC LIMIT 1""",
                (facet, f"{start}%", value)).fetchone() if value.strip() else None
            chosen.setdefault(facet, []).append(row[0]) if row else unknown.append(f"{facet}:{value}")
    return chosen, unknown


def from_text(conn: psycopg.Connection, text: str) -> tuple[str, dict[str, list[str]], list[str]]:
    """'sofa color:gray material:"faux leather"' -> ('sofa', {'color': ['Gray'], ...}, [what wasn't understood])"""
    typed: dict[str, list[str]] = {}
    for facet, value in _TYPED.findall(text):
        typed.setdefault(facet.lower(), []).append(value.strip('"'))
    return " ".join(_TYPED.sub(" ", text).split()), *understand(conn, typed)
