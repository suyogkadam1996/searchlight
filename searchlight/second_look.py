"""A second look: read the best products again, more carefully ("reranking").

Search by meaning is quick because every product got its numbers long before anybody searched. But these
numbers were made without knowing the question. The judge here reads the question and one product
TOGETHER, as a person would: "sofa cushions" - "patio sofa with cushions"? No, that is a sofa.

That is more careful, but slow. 43,000 products would take many minutes, so the judge only gets the best
30 that the two quick ways have found. It can't find anything new, it can only put them in a better order.
"""

from collections.abc import Sequence
from dataclasses import replace
from typing import Protocol

import psycopg

from searchlight.meaning import MODELS, RECIPES
from searchlight.together import add_up

MODEL = "jinaai/jina-reranker-v1-turbo-en"  # the best of two, see ADR 0005
LOOKED_AT = 30


class Judge(Protocol):
    def points(self, question: str, texts: list[str]) -> Sequence[float]: ...


class MiniJudge:
    """A small model (150 MB, free) that runs on our own computer."""

    def __init__(self, model: str = MODEL, folder: str | None = None):
        from fastembed.rerank.cross_encoder import TextCrossEncoder
        MODELS.mkdir(parents=True, exist_ok=True)
        self._model = TextCrossEncoder(model, cache_dir=str(MODELS), specific_model_path=folder)

    def points(self, question: str, texts: list[str]) -> Sequence[float]:
        # Texts of about the same length are read together. That saves a lot of empty space.
        order = sorted(range(len(texts)), key=lambda number: len(texts[number]))
        found = [0.0] * len(texts)
        for number, points in zip(order, self._model.rerank(question, [texts[n] for n in order], batch_size=8)):
            found[number] = float(points)
        return found


def texts_of(conn: psycopg.Connection, products: list[int], recipe: str = "text") -> list[str]:
    """What the judge reads about each product, in the same order."""
    found = {product: RECIPES[recipe](*fields) for product, *fields in conn.execute(
        "SELECT id, name, kind, description FROM products WHERE id = ANY(%s)", (products,))}
    return [found[product] for product in products]


def new_order(products: list[int], points: Sequence[float]) -> list[int]:
    """Best points first. With the same points, the old order stays."""
    return [product for _, _, product in sorted(
        (-value, place, product) for place, (product, value) in enumerate(zip(products, points, strict=True)))]


def half_and_half(products: list[int], points: Sequence[float]) -> list[int]:
    """The judge and the order so far count the same. Protects good results from a judge with a bad day."""
    return [product for product, _ in add_up(
        {"before": products, "judge": new_order(products, points)}, say={"before": 1, "judge": 1})]


def look_again(conn: psycopg.Connection, judge: Judge, question: str, hits: list) -> list:
    """The first 30 hits get a new order: half the judge's, half the old one. The others follow as before.
    The judge only reads name and kind. That was the best of eight ways (ADR 0005)."""
    first, rest = hits[:LOOKED_AT], hits[LOOKED_AT:]
    if len(first) < 2:
        return hits
    products = [hit.id for hit in first]
    by_id = {hit.id: hit for hit in first}
    points = judge.points(question, texts_of(conn, products, "name"))
    return [replace(by_id[product], before=products.index(product) + 1)
            for product in half_and_half(products, points)] + rest
