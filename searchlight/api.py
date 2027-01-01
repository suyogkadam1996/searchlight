"""The door for other programs: a web address they can ask.

    GET /search?q=sofa&color=gray&limit=5
    GET /suggest?q=cof
    GET /products/OR-09969
    GET /health

It can only read. The page /docs lets a person try everything in the browser.
"""

from collections.abc import Callable, Iterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from searchlight import filters as filtering
from searchlight.meaning import BgeSmall, Model, ready
from searchlight.search import article_number, by_number
from searchlight.shop import Shop
from searchlight.spelling import Speller


class Found(BaseModel):
    number: str
    name: str
    kind: str


class SearchAnswer(BaseModel):
    searched_for: str
    corrected: bool
    by_meaning: bool  # False = the model is missing, so only the words were compared
    results: list[Found]
    filters: dict[str, dict[str, int]]


class Suggestion(BaseModel):
    text: str
    products: int


class Details(Found):
    department: str
    description: str
    rating: float | None
    ratings: int


def create_app(database: str, load_model: Callable[[], Model] = BgeSmall) -> FastAPI:
    @asynccontextmanager
    async def life(app: FastAPI):
        # A small stock of database connections, because several programs may ask at the same time.
        with ConnectionPool(database, min_size=1, max_size=5, kwargs={"autocommit": True}) as pool:
            with pool.connection() as conn:
                app.state.speller = Speller.load(conn)
                app.state.model = load_model() if ready(conn) else None
            app.state.pool = pool
            yield

    app = FastAPI(title="Searchlight", description="Product search by words and by meaning.", lifespan=life)

    def open_shop(request: Request) -> Iterator[Shop]:
        state = request.app.state
        with state.pool.connection() as conn:
            yield Shop(conn, state.model, speller=state.speller)

    Open = Annotated[Shop, Depends(open_shop)]
    Text = Annotated[str, Query(max_length=200, description="What the customer typed")]
    Choice = Annotated[list[str], Query(max_length=10)]

    @app.get("/", include_in_schema=False)
    def front() -> RedirectResponse:
        return RedirectResponse("docs")

    @app.get("/search")
    def search(shop: Open, q: Text, limit: Annotated[int, Query(ge=1, le=50)] = 10, as_typed: bool = False,
               department: Choice = [], kind: Choice = [], color: Choice = [], material: Choice = [],
               style: Choice = [], rating: Choice = []) -> SearchAnswer:
        typed = {"department": department, "kind": kind, "color": color, "material": material, "style": style,
                 "rating": rating}
        chosen, unknown = filtering.understand(shop.conn, typed)
        if unknown:
            raise HTTPException(422, f"This filter doesn't exist: {', '.join(unknown)}")
        answer = shop.search(q, limit, chosen, as_typed)
        return SearchAnswer(
            searched_for=answer.corrected or q, corrected=answer.corrected is not None,
            by_meaning=shop.model is not None,
            results=[Found(number=article_number(hit.id), name=hit.name, kind=hit.kind) for hit in answer.hits],
            filters={facet: dict(values) for facet, values in shop.filters(answer).items()})

    @app.get("/suggest")
    def suggest(shop: Open, q: Text, limit: Annotated[int, Query(ge=1, le=20)] = 8) -> list[Suggestion]:
        return [Suggestion(text=text, products=number) for text, number in shop.suggest(q, limit)]

    @app.get("/products/{number}")
    def product(shop: Open, number: str) -> Details:
        found = by_number(shop.conn, number)
        if not found or not found.hits:
            raise HTTPException(404, "There is no such article number.")
        hit = found.hits[0]
        row = shop.conn.execute(
            "SELECT department, description, rating, ratings FROM products WHERE id = %s", (hit.id,)).fetchone()
        return Details(number=article_number(hit.id), name=hit.name, kind=hit.kind, department=row[0],
                       description=row[1], rating=row[2], ratings=row[3])

    @app.get("/health")
    def health(shop: Open) -> dict[str, int | bool]:
        return {"products": shop.conn.execute("SELECT count(*) FROM products").fetchone()[0],
                "by_meaning": shop.model is not None}

    return app

