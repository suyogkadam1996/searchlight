"""The shop's search box: everything a customer gets, in one place.

    shop = Shop(conn, model)
    shop.search("ligth bulb", filters={"color": ["White"]})
    shop.suggest("cof")
    shop.filters(answer)
"""

from collections.abc import Mapping
from dataclasses import replace

import psycopg

from searchlight import filters as filtering
from searchlight.meaning import Model
from searchlight.search import Answer, by_number, by_words, second_look, together
from searchlight.second_look import Judge
from searchlight.spelling import Speller
from searchlight.suggestions import suggest
from searchlight.together import DEPTH
from searchlight.words import plain


class Shop:
    def __init__(self, conn: psycopg.Connection, model: Model | None = None, judge: Judge | None = None,
                 speller: Speller | None = None):
        """Without a model, it still searches by words: a worse result beats no result.
        With a judge, the best products get a second look. Off until the final exam (ADR 0005)."""
        self.conn, self.model, self.judge = conn, model, judge
        self.speller = speller or Speller.load(conn)  # loading takes a moment, so it can be shared

    def search(self, text: str, limit: int = 10, filters: Mapping[str, list[str]] | None = None,
               as_typed: bool = False) -> Answer:
        """as_typed: the customer insists on the typed words, so nothing is corrected."""
        # 1. An article number: exactly this product, whatever the filters say.
        if (exact := by_number(self.conn, text)) is not None:
            return exact
        # 2. Typing mistakes.
        typed = " ".join(text.lower().split())
        wanted = typed if as_typed else self.speller.correct(typed)
        # 3. Filters.
        allowed = filtering.allowed(self.conn, filters or {})
        if allowed == []:
            return Answer()
        # 4. The search itself.
        if not self.model:
            found = by_words(self.conn, wanted, max(limit, DEPTH), allowed)
            answer = replace(found, hits=found.hits[:limit], products=[hit.id for hit in found.hits])
        elif self.judge:
            answer = second_look(self.conn, self.model, self.judge, wanted, limit, allowed)
        else:
            answer = together(self.conn, self.model, wanted, limit, allowed)
        return replace(answer, corrected=wanted) if not as_typed and wanted != plain(typed) else answer

    def suggest(self, typed: str, limit: int = 8) -> list[tuple[str, int]]:
        return suggest(self.conn, typed, self.speller, limit)

    def filters(self, answer: Answer) -> dict[str, list[tuple[str, int]]]:
        """Which filters make sense for this answer, with the number of products for each."""
        return filtering.count(self.conn, answer.products)
