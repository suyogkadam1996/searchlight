"""Typing mistakes: "ligth bulb" -> "light bulb".

The dictionary is the catalogue itself. An ordinary dictionary would "correct" brands and product names
that the shop really has.
"""

import re
from collections import Counter
from collections.abc import Iterable, Mapping

import psycopg

from searchlight.catalogue import Product
from searchlight.words import SMALL_WORDS, plain

COMMON = 20        # a correction must be a word that at least 20 products use
PART_COMMON = 100  # "roomtables" -> "room tables": both parts must be very common
_WORD = re.compile(r"[a-z]+")


def count_spellings(products: Iterable[Product]) -> Counter:
    """How many products use each word, exactly as it is written."""
    counts: Counter = Counter()
    for p in products:
        counts.update({word for word in _WORD.findall(plain(f"{p.name} {p.kind} {p.category} {p.description}"))
                       if len(word) > 2 and word not in SMALL_WORDS})
    return counts


def distance(one: str, other: str, most: int) -> int:
    """How many typing mistakes lie between two words: a letter too many, missing, wrong, or two letters
    swapped. Stops as soon as it is clear that there are more than "most"."""
    if abs(len(one) - len(other)) > most:
        return most + 1
    before, line = [], list(range(len(other) + 1))
    for i, a in enumerate(one, 1):
        before, last, line = line, before, [i]
        for j, b in enumerate(other, 1):
            cost = min(before[j] + 1, line[j - 1] + 1, before[j - 1] + (a != b))
            if i > 1 and j > 1 and a == other[j - 2] and one[i - 2] == b:
                cost = min(cost, last[j - 2] + 1)  # swapped: "gt" and "tg"
            line.append(cost)
        if min(line) > most:
            return most + 1
    return line[-1]


class Speller:
    def __init__(self, counts: Mapping[str, int]):
        self._counts = counts
        # People rarely get the first letter wrong, so only words with the same one are compared.
        self._by_letter: dict[str, list[str]] = {}
        for word, count in counts.items():
            if count >= COMMON:
                self._by_letter.setdefault(word[0], []).append(word)

    @classmethod
    def load(cls, conn: psycopg.Connection) -> "Speller":
        return cls(dict(conn.execute("SELECT word, products FROM spellings")))

    def correct_word(self, word: str) -> str:
        """The word itself if the shop knows it, or if nothing similar exists."""
        if word in self._counts or len(word) < 4 or word in SMALL_WORDS:
            return word
        most = 2 if len(word) >= 8 else 1  # in a short word, two mistakes could be any other word
        found = [(distance(word, other, most), -self._counts[other], other)
                 for other in self._by_letter.get(word[0], ()) if abs(len(word) - len(other)) <= most]
        best = min((item for item in found if item[0] <= most), default=None)
        if best and best[0] == 1:
            return best[2]
        return self._split(word) or (best[2] if best else word)

    def _split(self, word: str) -> str | None:
        """"roomtables" -> "room tables", if somebody forgot the space."""
        pairs = [(word[:cut], word[cut:]) for cut in range(3, len(word) - 2)]
        known = [(min(self._counts.get(a, 0), self._counts.get(b, 0)), a, b) for a, b in pairs]
        rarest, a, b = max(known, default=(0, "", ""))
        return f"{a} {b}" if rarest >= PART_COMMON else None

    def correct(self, text: str) -> str:
        """The whole search. Everything that is right stays exactly as it was typed."""
        return _WORD.sub(lambda match: self.correct_word(match[0]), plain(text)) if text.strip() else text


def build(conn: psycopg.Connection, products: Iterable[Product]) -> None:
    conn.execute("TRUNCATE spellings")
    with conn.cursor().copy("COPY spellings (word, products) FROM STDIN") as copy:
        for row in count_spellings(products).items():
            copy.write_row(row)
