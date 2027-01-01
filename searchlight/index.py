"""Builds the index: for each word, which products contain it, and how many points that is worth.

The points follow BM25, the formula behind most search engines. It has three ideas:
  1. A rare word says more than a common one. ("hamper" is worth more than "white")
  2. A word that comes up again counts more, but less and less each time.
  3. A word in a short text counts more than the same word in a long text.
"""

import math
from collections import Counter, defaultdict
from collections.abc import Iterable

import psycopg

from searchlight.catalogue import Product
from searchlight.words import to_words

REPEAT = 1.2   # "k1": how much repeating a word helps
LENGTH = 0.75  # "b": how much a long text is held back (0 = not at all, 1 = fully)

# A word in the name says more than one somewhere in the description. Other numbers were tried and make
# hardly any difference (scripts/try_settings.py, ADR 0002).
WEIGHTS = {"name": 3, "kind": 2, "category": 1, "features": 1, "description": 1}


def count_words(product: Product, weights: dict[str, int] = WEIGHTS) -> Counter:
    """How often each word is in the product. A word in the name counts three times."""
    counts: Counter = Counter()
    for field, weight in weights.items():
        for word in to_words(getattr(product, field)):
            counts[word] += weight
    return counts


def rarity(products_with_word: int, all_products: int) -> float:
    """Idea 1 ("IDF"): 1 of 43,000 products -> about 10, half of them -> about 0.7."""
    return math.log(1 + (all_products - products_with_word + 0.5) / (products_with_word + 0.5))


def strength(count: int, length: int, average_length: float,
             repeat: float = REPEAT, held_back: float = LENGTH) -> float:
    """Ideas 2 and 3: grows with the count, but never above REPEAT + 1."""
    return count * (repeat + 1) / (count + repeat * (1 - held_back + held_back * length / average_length))


def calculate(products: Iterable[Product], weights: dict[str, int] = WEIGHTS,
              repeat: float = REPEAT, held_back: float = LENGTH) -> dict[str, list[tuple[int, float]]]:
    """word -> [(product, points), ...]"""
    found = defaultdict(list)
    lengths = {}
    for product in products:
        counts = count_words(product, weights)
        lengths[product.id] = sum(counts.values())
        for word, count in counts.items():
            found[word].append((product.id, count))
    average = sum(lengths.values()) / len(lengths) if lengths else 0
    return {
        word: [(product, rarity(len(places), len(lengths))
                * strength(count, lengths[product], average, repeat, held_back))
               for product, count in places]
        for word, places in found.items()
    }


def build(conn: psycopg.Connection, products: list[Product]) -> int:
    """Calculate and save the index. Returns the number of different words."""
    index = calculate(products)
    conn.execute("TRUNCATE words")
    with conn.cursor().copy("COPY words (word, products, points) FROM STDIN") as copy:
        for word, places in index.items():
            copy.write_row((word, [p for p, _ in places], [round(points, 4) for _, points in places]))
    return len(index)
