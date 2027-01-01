"""Only for the web app: the demo accounts, the departments on the first page, and Lena's list."""

from dataclasses import dataclass

import psycopg

from searchlight import catalogue
from searchlight.search import Answer
from searchlight.users import User, save_user

PASSWORD = "searchlight-demo"  # public on purpose: the demo has no private data
ACCOUNTS = [User("clara@hotel-seeblick.example", "Clara", "customer"),
            User("lena@oakroom.example", "Lena", "shop")]
EXAMPLES = ["bed for my puppy", "pouffe", "ligth bulb", "garbage can", "cosy light for reading", "OR-09969"]
# What people can look at on the first page, in the words of a customer.
TILES = [("Furniture", "🛋️"), ("Lighting", "💡"), ("Rugs", "🧶"), ("Bed & Bath", "🛏️"), ("Décor & Pillows", "🖼️"),
         ("Storage & Organization", "🧺"), ("Kitchen & Tabletop", "🍳"), ("Outdoor", "🌳"), ("Baby & Kids", "🧸"),
         ("Home Improvement", "🛠️"), ("Pet", "🐶"), ("Holiday Décor", "🎄")]


def direct(address: str) -> str:
    """Neon offers two addresses. The one with "-pooler" can't do everything we need, the other one can."""
    return address.replace("-pooler.", ".", 1)


def prepare(conn: psycopg.Connection) -> bool:
    """Tables and demo accounts. True if the shop has products and can open."""
    catalogue.make_tables(conn)
    for user in ACCOUNTS:
        if not conn.execute("SELECT EXISTS (SELECT FROM users WHERE email = %s)", (user.email,)).fetchone()[0]:
            save_user(conn, user, PASSWORD)
    conn.execute("DELETE FROM search_log WHERE at < now() - interval '1 day'")
    return conn.execute("SELECT EXISTS (SELECT FROM products) AND EXISTS (SELECT FROM words)").fetchone()[0]


def departments(conn: psycopg.Connection) -> dict[str, tuple[int, list[tuple[str, int]]]]:
    """{"Pet": (164, [("Pet Gates", 52), ...])} for the tiles on the first page."""
    wanted = [name for name, _ in TILES]
    found = {name: (number, []) for name, number in conn.execute(
        "SELECT department, count(*)::int FROM products WHERE department = ANY(%s) GROUP BY department", (wanted,))}
    for name, kind, number in conn.execute("""
            SELECT d.value, k.value, count(*)::int
            FROM product_facets AS d JOIN product_facets AS k ON k.product = d.product AND k.facet = 'kind'
            WHERE d.facet = 'department' AND d.value = ANY(%s)
            GROUP BY d.value, k.value ORDER BY count(*) DESC, k.value""", (wanted,)):
        if len(found[name][1]) < 12:
            found[name][1].append((kind, number))
    return found


def remember(conn: psycopg.Connection, visit: str, typed: str, answer: Answer) -> int:
    return conn.execute("""
        INSERT INTO search_log (visit, typed, corrected, unknown, found) VALUES (%s, %s, %s, %s, %s) RETURNING id""",
        (visit, typed[:200], answer.corrected, answer.unknown, len(answer.products))).fetchone()[0]


def pick(conn: psycopg.Connection, visit: str, search: int, place: int) -> None:
    """The customer says: this is what I wanted."""
    conn.execute("UPDATE search_log SET picked = %s WHERE id = %s AND visit = %s", (place, search, visit))


@dataclass(frozen=True)
class Typed:
    typed: str
    corrected: str | None
    unknown: list[str]
    picked: int | None


def searches(conn: psycopg.Connection, visit: str) -> list[Typed]:
    """The newest first. Every visitor only sees the searches of the own visit."""
    return [Typed(*row) for row in conn.execute(
        "SELECT typed, corrected, unknown, picked FROM search_log WHERE visit = %s ORDER BY id DESC LIMIT 100", (visit,))]
