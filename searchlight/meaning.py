"""Search by meaning: a small AI model turns a text into 384 numbers (an "embedding").

Texts with a similar meaning get similar numbers, even if they share no word: "bed side table" and
"nightstand". Every product gets its numbers once. A search gets its numbers when it is typed, and then
we look for the nearest products.

The model (BGE small, MIT licence, 67 MB) runs on our own computer. It can't write or answer anything.
No search leaves the computer, and it costs nothing.
"""

import hashlib
import os
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Protocol

import psycopg

MODEL = "BAAI/bge-small-en-v1.5"
MODELS = Path(os.environ.get("SEARCHLIGHT_MODELS", Path.home() / ".searchlight" / "models"))

# Which text describes a product? A long one says more, but the important words can drown in it.
RECIPES = {
    "name": lambda name, kind, description: f"{name}. {kind}".strip(". "),
    "text": lambda name, kind, description: f"{name}. {kind}. {description[:300]}".strip(". "),
}
RECIPE = "text"  # the one the shop uses
PORTION = 256    # saved after each portion, so an interruption costs only seconds


class Model(Protocol):
    """What we need from a model. The tests use a tiny stand-in."""
    name: str

    def products(self, texts: list[str]) -> Iterable[list[float]]: ...

    def question(self, text: str) -> list[float]: ...


class BgeSmall:
    name = MODEL
    # The makers suggest putting this in front of a question, and say it matters little in this version.
    # We measured it: 7 points better (ADR 0003).
    HINT = "Represent this sentence for searching relevant passages: "

    def __init__(self, hint: bool = True, folder: str | None = None):
        # Loaded only when needed: this takes a second, and searching by words doesn't need it.
        from fastembed import TextEmbedding
        MODELS.mkdir(parents=True, exist_ok=True)
        self._hint = self.HINT if hint else ""
        self._model = TextEmbedding(MODEL, cache_dir=str(MODELS), specific_model_path=folder)

    def products(self, texts: list[str]) -> Iterable[list[float]]:
        return self._model.embed(texts, batch_size=32)

    def question(self, text: str) -> list[float]:
        return next(iter(self._model.embed([self._hint + text])))


def as_text(numbers: Iterable[float]) -> str:
    """The way pgvector wants to read it: [0.1,0.2,...]"""
    return "[" + ",".join(f"{number:.6f}" for number in numbers) + "]"


def _fingerprint(model: str, text: str) -> str:
    return hashlib.md5(f"{model}\n{text}".encode()).hexdigest()


def missing(conn: psycopg.Connection, model: str, recipe: str) -> list[tuple[int, str, str]]:
    """(product, text, fingerprint) for every product that is new or has changed. Longest text first:
    texts of the same length are quicker together, and the time left is never guessed too short."""
    done = dict(conn.execute("SELECT product, fingerprint FROM meanings WHERE recipe = %s", (recipe,)))
    todo = []
    for product, *fields in conn.execute("SELECT id, name, kind, description FROM products"):
        text = RECIPES[recipe](*fields)
        if done.get(product) != (mark := _fingerprint(model, text)):
            todo.append((product, text, mark))
    return sorted(todo, key=lambda item: (-len(item[1]), item[0]))


def build(conn: psycopg.Connection, load: Callable[[], Model], name: str, recipe: str) -> Iterator[tuple[int, int]]:
    """Make the missing meanings. Reports (done, all) after each portion. Can be stopped and started again."""
    conn.execute("DELETE FROM meanings WHERE recipe = %s AND product NOT IN (SELECT id FROM products)", (recipe,))
    todo = missing(conn, name, recipe)
    if not todo:
        return
    model = load()
    for start in range(0, len(todo), PORTION):
        portion = todo[start:start + PORTION]
        numbers = model.products([text for _, text, _ in portion])
        with conn.transaction(), conn.cursor() as cursor:
            cursor.executemany("""
                INSERT INTO meanings (recipe, product, fingerprint, meaning) VALUES (%s, %s, %s, %s::halfvec)
                ON CONFLICT (recipe, product)
                DO UPDATE SET fingerprint = excluded.fingerprint, meaning = excluded.meaning""",
                [(recipe, product, mark, as_text(vector))
                 for (product, _, mark), vector in zip(portion, numbers, strict=True)])
        yield start + len(portion), len(todo)


def ready(conn: psycopg.Connection, recipe: str = RECIPE) -> bool:
    """Does every product have its numbers?"""
    return conn.execute("""
        SELECT EXISTS (SELECT FROM meanings WHERE recipe = %(recipe)s) AND NOT EXISTS (
            SELECT FROM products WHERE id NOT IN (SELECT product FROM meanings WHERE recipe = %(recipe)s))""",
        {"recipe": recipe}).fetchone()[0]
