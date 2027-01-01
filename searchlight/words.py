"""Cuts a text into words that can be compared.

The products and the customer's search go through the same function. Otherwise "Chairs" in the search
would never meet "chair" in the catalogue.
"""

import re
import unicodedata
from functools import lru_cache

import snowballstemmer

_stemmer = snowballstemmer.stemmer("english")

# Words that are in almost every text and say nothing about the product.
SMALL_WORDS = frozenset(
    "a an and are as at be by can for from has have i in is it its me my need of on or our so some that "
    "the their this to want we will with you your".split())

# 48'' and 48" both mean 48 inch.
_INCH = re.compile(r"(?<=\d)\s*(?:''|\")")
# Numbers stay whole (4.5), and "7qt" becomes "7" and "qt".
_WORD = re.compile(r"\d+(?:\.\d+)?|[a-z]+")


@lru_cache(maxsize=200_000)
def stem(word: str) -> str:
    """chairs -> chair, baskets -> basket. Numbers stay as they are."""
    return word if word[0].isdigit() else _stemmer.stemWord(word)


def plain(text: str) -> str:
    """Small letters, no accents, simple quotes: "Décor" -> "decor"."""
    text = text.lower().replace("’", "'").replace("”", '"').replace("″", '"')
    # é -> e, so that "decor" finds "décor".
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def to_words(text: str) -> list[str]:
    """'Décor for 2 Chairs, 48\\'\\' wide' -> ['decor', '2', 'chair', '48', 'inch', 'wide']"""
    text = _INCH.sub(" inch ", plain(text)).replace("'s ", " ")
    return [stem(word) for word in _WORD.findall(text) if word not in SMALL_WORDS]
