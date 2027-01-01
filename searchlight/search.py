"""Search by words."""

import re
from dataclasses import dataclass, field

import psycopg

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


@dataclass(frozen=True)
class Answer:
    hits: list[Hit] = field(default_factory=list)
    found: int = 0                                     # all products with at least one of the words
    unknown: list[str] = field(default_factory=list)   # words that are in no product at all


def search(conn: psycopg.Connection, text: str, limit: int = 10) -> Answer:
    # Somebody who types an article number wants exactly this product, not a similar one.
    if number := _NUMBER.fullmatch(text):
        row = conn.execute("SELECT id, name, kind FROM products WHERE id = %s", (int(number[1]),)).fetchone()
        return Answer([Hit(*row, score=0, why={})], 1) if row else Answer()
    return by_words(conn, text, limit)


def by_words(conn: psycopg.Connection, text: str, limit: int = 10) -> Answer:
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
    rows = conn.execute("""
        WITH best AS (
            SELECT place.product, round(sum(place.points)::numeric, 3) AS score, jsonb_object_agg(word, place.points) AS why,
                   count(*) OVER () AS found
            FROM words, unnest(words.products, words.points) AS place (product, points)
            WHERE word = ANY(%s)
            GROUP BY place.product
            ORDER BY score DESC, place.product
            LIMIT %s)
        SELECT id, name, kind, score, why, found
        FROM best JOIN products ON id = best.product
        ORDER BY score DESC, id""", (words, limit)).fetchall()
    return Answer(
        hits=[Hit(*row[:3], score=float(row[3]), why={typed.get(word, word): points for word, points in row[4].items()})
              for row in rows],
        found=rows[0][5] if rows else 0,
        unknown=[typed.get(word, word) for word in words if word not in known],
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
