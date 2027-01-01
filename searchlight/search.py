"""Search by words, by meaning, and by both together."""

import re
from dataclasses import dataclass, field, replace

import psycopg

from searchlight.meaning import RECIPE, Model, as_text
from searchlight.second_look import LOOKED_AT, Judge, look_again
from searchlight.together import DEPTH, add_up
from searchlight.words import to_words

# The shop's own article number: OR-00123
_NUMBER = re.compile(r"\s*or-?(\d{1,6})\s*", re.IGNORECASE)


def article_number(product_id: int) -> str:
    return f"OR-{product_id:05d}"


@dataclass(frozen=True)
class Hit:
    id: int
    name: str
    kind: str
    score: float
    why: dict[str, float]  # the words that were found, and the points for each
    places: dict[str, int] = field(default_factory=dict)  # together: on which place each way had it
    before: int | None = None  # second look: the place before the judge read it


@dataclass(frozen=True)
class Answer:
    hits: list[Hit] = field(default_factory=list)
    found: int = 0                                     # all products with at least one of the words
    unknown: list[str] = field(default_factory=list)   # words that are in no product at all
    products: list[int] = field(default_factory=list)  # more than is shown, for the numbers next to the filters
    corrected: str | None = None                       # searched for this instead, because of a typing mistake


def second_look(conn: psycopg.Connection, model: Model, judge: Judge, text: str, limit: int = 10,
                allowed: list[int] | None = None) -> Answer:
    answer = together(conn, model, text, max(limit, LOOKED_AT), allowed)
    return replace(answer, hits=look_again(conn, judge, text, answer.hits)[:limit])


def by_number(conn: psycopg.Connection, text: str) -> Answer | None:
    """Somebody who types an article number wants exactly this product, not a similar one.

    None = this is no article number, so search.
    """
    if not (number := _NUMBER.fullmatch(text)):
        return None
    row = conn.execute("SELECT id, name, kind FROM products WHERE id = %s", (int(number[1]),)).fetchone()
    return Answer([Hit(*row, score=0, why={})], 1) if row else Answer()


def _only(column: str, allowed: list[int] | None) -> str:
    """The filters. They work BEFORE the best are chosen. If we took the best 100 first and filtered then,
    "gray sofa" could end with three results although the shop has hundreds."""
    return "" if allowed is None else f"AND {column} = ANY(%(allowed)s)"


def by_words(conn: psycopg.Connection, text: str, limit: int = 10, allowed: list[int] | None = None) -> Answer:
    """Look up each word in the index, add up the points per product, best first."""
    # stem -> the word as the customer typed it: the index knows "laundri", people read "laundry".
    typed: dict[str, str] = {}
    for part in text.split():
        for word in to_words(part):
            typed.setdefault(word, part.lower().strip(",.;:!?()"))
    words = list(dict.fromkeys(to_words(text)))
    if not words:
        return Answer()
    known = {word for word, in conn.execute("SELECT word FROM words WHERE word = ANY(%s)", (words,))}
    rows = conn.execute(f"""
        WITH best AS (
            SELECT place.product, round(sum(place.points)::numeric, 3) AS score, jsonb_object_agg(word, place.points) AS why,
                   count(*) OVER () AS found
            FROM words, unnest(words.products, words.points) AS place (product, points)
            WHERE word = ANY(%(words)s) {_only("place.product", allowed)}
            GROUP BY place.product
            ORDER BY score DESC, place.product
            LIMIT %(limit)s)
        SELECT id, name, kind, score, why, found
        FROM best JOIN products ON id = best.product
        ORDER BY score DESC, id""", {"words": words, "limit": limit, "allowed": allowed}).fetchall()
    return Answer(
        hits=[Hit(*row[:3], score=float(row[3]), why={typed.get(word, word): points for word, points in row[4].items()})
              for row in rows],
        found=rows[0][5] if rows else 0,
        unknown=[typed.get(word, word) for word in words if word not in known],
    )


def by_meaning(conn: psycopg.Connection, model: Model, text: str, limit: int = 10, recipe: str = RECIPE,
               allowed: list[int] | None = None) -> Answer:
    """Turn the search into numbers, and show the products with the most similar numbers.

    There is always a result, because something is always the most similar. The score goes from
    0 (nothing in common) to 1 (the same).
    """
    if not text.strip():
        return Answer()
    # <=> is the distance between two meanings. All 43,000 are compared, so none is missed (ADR 0003).
    rows = conn.execute(f"""
        WITH nearest AS (
            SELECT product, meaning <=> %(question)s::halfvec AS distance
            FROM meanings WHERE recipe = %(recipe)s {_only("product", allowed)}
            ORDER BY distance, product LIMIT %(limit)s)
        SELECT id, name, kind, 1 - distance
        FROM nearest JOIN products ON id = product
        ORDER BY distance, id""",
        {"question": as_text(model.question(text)), "recipe": recipe, "limit": limit,
         "allowed": allowed}).fetchall()
    return Answer([Hit(*row, why={}) for row in rows], len(rows))


def together(conn: psycopg.Connection, model: Model, text: str, limit: int = 10,
             allowed: list[int] | None = None) -> Answer:
    """Ask both ways, and make one list out of two."""
    answers = {"words": by_words(conn, text, DEPTH, allowed),
               "meaning": by_meaning(conn, model, text, DEPTH, allowed=allowed)}
    hits = {hit.id: hit for answer in answers.values() for hit in answer.hits}
    lists = {way: [hit.id for hit in answer.hits] for way, answer in answers.items()}
    best = add_up(lists)
    return Answer(
        hits=[Hit(product, hits[product].name, hits[product].kind, score, why={},
                  places={way: shown.index(product) + 1 for way, shown in lists.items() if product in shown})
              for product, score in best[:limit]],
        found=len(best),
        unknown=answers["words"].unknown,
        products=[product for product, _ in best],
    )


def every_word(conn: psycopg.Connection, text: str, limit: int = 10) -> Answer:
    """What a very simple search does: every word must be there, and there are no points.

    Not used in the shop. It is the yardstick: each better search must beat it.
    """
    words = list(dict.fromkeys(to_words(text)))
    rows = conn.execute("""
        SELECT id, name, kind, count(*) OVER ()
        FROM (SELECT unnest(products) AS product FROM words WHERE word = ANY(%s)) AS place
        JOIN products ON id = place.product
        GROUP BY id HAVING count(*) = %s ORDER BY id LIMIT %s""", (words, len(words), limit)).fetchall()
    return Answer([Hit(*row[:3], score=0, why={}) for row in rows], rows[0][3] if rows else 0)
