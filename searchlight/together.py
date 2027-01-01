"""Makes one list out of several ("fusion").

Words give points (24.1), meaning gives a similarity (0.78). These numbers can't be compared, like euros
and kilometres. But a place can: third is third. So each way gives points for its places only
("reciprocal rank fusion", RRF):

    points = 1 / (60 + place)

Place 1 gives 1/61, place 10 gives 1/70. A product that both ways find, even on middle places, beats a
product that only one of them puts on top.
"""

from collections import defaultdict
from collections.abc import Mapping

DEPTH = 100    # how many products each way may name
CALM = 60      # the bigger, the less the first places stand out. 60 comes from the first paper about RRF
SAY = {"words": 1.0, "meaning": 1.0}  # how much each way counts


def add_up(lists: Mapping[str, list[int]], calm: float = CALM,
           say: Mapping[str, float] = SAY) -> list[tuple[int, float]]:
    """{"words": [7, 3], "meaning": [3, 9]} -> [(3, points), (7, points), (9, points)]"""
    points = defaultdict(float)
    for way, products in lists.items():
        for place, product in enumerate(products, 1):
            points[product] += say[way] / (calm + place)
    return sorted(points.items(), key=lambda item: (-item[1], item[0]))


def add_up_scores(lists: Mapping[str, list[tuple[int, float]]], say: Mapping[str, float] = SAY) -> list[tuple[int, float]]:
    """The other idea: use the scores, but stretch each list first, so that its best product has 1 and its
    last one 0. Keeps how far apart the products are. Only used in scripts/try_together.py."""
    points = defaultdict(float)
    for way, products in lists.items():
        if not products:
            continue
        scores = [score for _, score in products]
        low, span = min(scores), (max(scores) - min(scores)) or 1
        for product, score in products:
            points[product] += say[way] * (score - low) / span
    return sorted(points.items(), key=lambda item: (-item[1], item[0]))
