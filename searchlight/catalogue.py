"""The shop's catalogue: download it, read it, save it, look around in it.

The products are real. They come from WANDS, a public collection by the online shop Wayfair (MIT
licence): https://github.com/wayfair/WANDS
"""

import csv
import hashlib
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import psycopg

# One exact version, so the numbers we measure can be repeated by anybody.
FOLDER = "https://raw.githubusercontent.com/wayfair/WANDS/3b74dcf4ba29ab8ff3e6a50b5b09fc627cb882b5/dataset/"
SOURCE = FOLDER + "product.csv"
FINGERPRINT = "d993926254572e6eba96c8fd87cc549a17fb91ad3748308036eee4cf92b10ac6"
TABLES = Path(__file__).resolve().parent.parent / "db"


@dataclass(frozen=True)
class Product:
    id: int
    name: str
    kind: str                # "Accent Chairs, Dining Chairs"
    kinds: tuple[str, ...]   # the same one by one, because some names contain a comma themselves
    department: str
    category: str
    description: str
    features: str  # only needed to build the index, not saved
    details: str   # the same as it stands in the catalogue: "color : gray|height:39.6", for the filters
    rating: float | None
    ratings: int


def download(target: Path, source: str = SOURCE, fingerprint: str = FINGERPRINT) -> None:
    """Get a file, and make sure it is exactly the one we expect."""
    seen = hashlib.sha256()
    with urllib.request.urlopen(source, timeout=60) as answer, open(target, "wb") as file:
        while piece := answer.read(1 << 20):
            seen.update(piece)
            file.write(piece)
    if seen.hexdigest() != fingerprint:
        target.unlink()
        raise ValueError("The downloaded file is incomplete or was changed.")


def useful_features(text: str) -> str:
    """'color : gray|drawers : yes|organic : no|height:39.6' -> 'gray drawers'

    The catalogue writes "mattress : no" for a bed without a mattress. If we kept the word, a search
    for a mattress would find this bed. Bare measurements are left out too: they match by accident.
    """
    useful = []
    for feature in text.split("|"):
        name, _, value = (part.strip() for part in feature.partition(":"))
        if value == "yes":
            useful.append(name)
        elif value != "no" and any(c.isalpha() for c in value):
            useful.append(value)
    return " ".join(dict.fromkeys(useful))  # each one once, in the same order


def read(path: Path) -> Iterator[Product]:
    csv.field_size_limit(10_000_000)
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            category = (row["category hierarchy"] or "").strip()
            yield Product(
                id=int(row["product_id"]),
                name=row["product_name"].strip(),
                kind=", ".join((row["product_class"] or "").split("|")),
                kinds=tuple(filter(None, (row["product_class"] or "").split("|"))),
                department=category.split(" / ")[0].strip() or "Other",
                category=category,
                description=(row["product_description"] or "").strip(),
                features=useful_features(row["product_features"] or ""),
                details=row["product_features"] or "",
                rating=float(row["average_rating"]) if row["average_rating"] else None,
                ratings=int(float(row["rating_count"] or 0)),
            )


def make_tables(conn: psycopg.Connection) -> None:
    for file in sorted(TABLES.glob("*.sql")):
        conn.execute(file.read_text())


def save(conn: psycopg.Connection, products: list[Product]) -> None:
    """Replace the whole catalogue."""
    conn.execute("TRUNCATE products")
    with conn.cursor().copy(
            "COPY products (id, name, kind, department, category, description, rating, ratings) FROM STDIN") as copy:
        for p in products:
            copy.write_row((p.id, p.name, p.kind, p.department, p.category, p.description, p.rating, p.ratings))


def departments(conn: psycopg.Connection) -> list[tuple[str, int, list[str]]]:
    """Every department with its number of products and its five biggest kinds of products."""
    return conn.execute("""
        WITH kinds AS (
            SELECT department, kind, count(*) AS n,
                   row_number() OVER (PARTITION BY department ORDER BY (kind = ''), count(*) DESC, kind) AS place
            FROM products GROUP BY department, kind)
        SELECT department, sum(n)::int,
               coalesce(array_agg(kind ORDER BY place) FILTER (WHERE place <= 5 AND kind <> ''), '{}')
        FROM kinds GROUP BY department ORDER BY sum(n) DESC, department""").fetchall()


def kinds(conn: psycopg.Connection, department: str) -> list[tuple[str, int, str]]:
    """Every kind of product in a department, with one example (the one most people rated)."""
    return conn.execute("""
        SELECT kind, count(*)::int, (array_agg(name ORDER BY ratings DESC, id))[1]
        FROM products WHERE lower(department) = lower(%s) AND kind <> ''
        GROUP BY kind ORDER BY count(*) DESC, kind""", (department,)).fetchall()
