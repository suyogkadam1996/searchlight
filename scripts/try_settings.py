"""Would other settings for BM25 be better? Tries some on the practice half. Changes nothing. ~3 minutes.

    python scripts/try_settings.py
"""

import heapq
import tempfile
from collections import defaultdict
from pathlib import Path

from _start import connect_to_shop

from searchlight import catalogue, exam, index
from searchlight.words import to_words

NOW = index.WEIGHTS
TRIES = {
    "as it is now": {},
    "every field counts the same": {"weights": dict.fromkeys(NOW, 1)},
    "only the name": {"weights": {"name": 1}},
    "the name counts 8 times": {"weights": {**NOW, "name": 8}},
    "without the description": {"weights": {**NOW, "description": 0}},
    "without the features": {"weights": {**NOW, "features": 0}},
    "repeating helps less (k1 = 0.6)": {"repeat": 0.6},
    "repeating helps more (k1 = 2)": {"repeat": 2.0},
    "long texts held back less (b = 0.5)": {"held_back": 0.5},
}

asked = exam.questions(connect_to_shop())
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "product.csv"
    catalogue.download(file)
    products = list(catalogue.read(file))


def measure(settings: dict) -> list[exam.Result]:
    places = index.calculate(products, **settings)

    def search(text: str) -> list[int]:
        scores = defaultdict(float)
        for word in dict.fromkeys(to_words(text)):
            for product, points in places.get(word, []):
                scores[product] += points
        return heapq.nsmallest(exam.FIRST, scores, key=lambda product: (-round(scores[product], 3), product))

    return exam.measure(asked, search)


now = measure({})
print(f"{'':<38}{'order':>7}{'right ones':>12}   compared with now")
for title, settings in TRIES.items():
    results = measure(settings) if settings else now
    order, found = (exam.average([getattr(r, what) for r in results]).value for what in ("order", "found"))
    change = exam.difference(results, now)
    verdict = "" if not settings else f"{change.value:+.1f} ±{change.margin:.1f}"
    print(f"{title:<38}{order:>7.1f}{found:>12.1f}   {verdict}", flush=True)
