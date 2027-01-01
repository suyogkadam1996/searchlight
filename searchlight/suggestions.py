"""Suggestions while typing: "cof" -> "coffee table", "coffee maker", ...

A real shop would suggest what many customers have typed. We have no customers, so the suggestions come from
the product names. In English the thing itself stands at the end of a name: "solid wood platform bed" is a
bed, a platform bed, a wood platform bed. These endings, counted over all products, are good suggestions.
"""

import re
from collections import Counter
from collections.abc import Iterable

import psycopg

from searchlight.catalogue import Product
from searchlight.spelling import Speller
from searchlight.words import SMALL_WORDS, plain

ENOUGH = 8    # a suggestion must lead to at least this many products
LONGEST = 4   # words
# What comes after these words describes the thing, but isn't the thing: "bed with storage".
_AFTER = re.compile(r"\s(?:with|in|for|by|from|w/|up to|includes?)\s.*|[,(/–-]\s.*")
_LETTERS = re.compile(r"[a-z]+(?:-[a-z]+)*")
_COUNTING = {"piece", "set", "pack", "pair", "inch", "ft", "tier", "light", "drawer", "person", "panel"}


def endings(name: str) -> list[str]:
    """'84'' solid wood platform bed with storage' -> ['bed', 'platform bed', 'wood platform bed', ...]"""
    words = _AFTER.sub("", plain(name)).split()
    found = []
    for length in range(1, LONGEST + 1):
        part = words[-length:]
        if len(part) < length or not _LETTERS.fullmatch(part[0]):
            break  # a number or a sign: the phrase ends here
        if part[0] not in SMALL_WORDS and not (length > 1 and part[0] in _COUNTING) and len(" ".join(part)) > 2:
            found.append(" ".join(part))
    return found


def collect(products: Iterable[Product]) -> dict[str, int]:
    counts: Counter = Counter()
    for product in products:
        # The kind helps where names don't: no product is called "dog bed", but there are "dog beds & mats".
        counts.update({*endings(product.name), *(plain(kind) for kind in product.kinds)})
    return {text: number for text, number in counts.items() if number >= ENOUGH}


def build(conn: psycopg.Connection, products: Iterable[Product]) -> None:
    conn.execute("TRUNCATE suggestions")
    with conn.cursor().copy("COPY suggestions (text, products) FROM STDIN") as copy:
        for row in collect(products).items():
            copy.write_row(row)


def suggest(conn: psycopg.Connection, typed: str, speller: Speller | None = None,
            limit: int = 8) -> list[tuple[str, int]]:
    """Suggestions that begin with the typed letters first, then those with a later word that does."""
    typed = " ".join(plain(typed).split()) + (" " if typed.endswith(" ") else "")
    if len(typed.strip()) < 2:
        return []
    found = _look_up(conn, typed, limit)
    if not found and speller:
        # The last word isn't finished yet, so only the words before it are corrected, if there are any.
        before, _, last = typed.rpartition(" ")
        corrected = f"{speller.correct(before)} {last}" if before else speller.correct(last)
        if corrected != typed:
            found = _look_up(conn, corrected, limit)
    return found


def _look_up(conn: psycopg.Connection, typed: str, limit: int) -> list[tuple[str, int]]:
    safe = re.sub(r"([%_\\])", r"\\\1", typed)
    return conn.execute("""
        SELECT text, products FROM suggestions
        WHERE text LIKE %(start)s OR text LIKE %(later)s
        ORDER BY text NOT LIKE %(start)s, products DESC, text LIMIT %(limit)s""",
        {"start": f"{safe}%", "later": f"% {safe}%", "limit": limit}).fetchall()
