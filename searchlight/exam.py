"""The exam: how good is a search?

People looked at 480 real searches and marked products as right ("Exact"), partly right ("Partial") or
wrong ("Irrelevant"). We let our search answer the same 480 and compare.

The searches are divided into two halves (data/exam/halves.json):
  practice  used while building, as often as we like
  secret    not even loaded into the database. It is opened once, for the final exam.
If we only used one set, we would slowly fit the search to exactly these questions, and the mark
would look better than the search really is.
"""

import csv
import json
import math
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean, stdev

import psycopg

from searchlight.catalogue import FOLDER

SEARCHES = (FOLDER + "query.csv", "63b61660560fecc33ec490804c7e2b81402ee3e7c31a9cbb5e03736639f68e95")
MARKS = (FOLDER + "label.csv", "c11fe81ad62f17f56f316b0ec9630ebe8fbe1393578cb0ca4f05c17253a180ef")
HALVES = json.loads((Path(__file__).resolve().parent.parent / "data/exam/halves.json").read_text())

RIGHT, PARTLY, WRONG = 2, 1, 0
_MEANING = {"Exact": RIGHT, "Partial": PARTLY, "Irrelevant": WRONG}
# A partly right product is worth half. A product nobody marked counts as wrong, although we don't know.
WORTH = {RIGHT: 1.0, PARTLY: 0.5, WRONG: 0.0}
FIRST = 10  # people rarely look further than the first ten
DEEP = 50   # enough to find ten products that somebody has marked


def one_mark(marks: list[int]) -> int:
    """Some products were marked twice. The more frequent mark counts; if that is a draw, the stricter one."""
    counts = Counter(marks)
    return min(counts, key=lambda mark: (-counts[mark], mark))


@dataclass(frozen=True)
class Question:
    id: int
    text: str
    marks: dict[int, int]  # product -> mark


def read(searches: Path, marks: Path, half: list[int]) -> list[Question]:
    """One half of the exam, from the two downloaded files."""
    wanted = set(half)
    with open(searches, encoding="utf-8", newline="") as file:
        texts = {int(row["query_id"]): row["query"] for row in csv.DictReader(file, delimiter="\t")}
    found: dict[int, dict[int, list[int]]] = defaultdict(lambda: defaultdict(list))
    with open(marks, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            if int(row["query_id"]) in wanted:
                found[int(row["query_id"])][int(row["product_id"])].append(_MEANING[row["label"]])
    return [Question(number, texts[number], {product: one_mark(given) for product, given in found[number].items()})
            for number in sorted(wanted)]


def load(conn: psycopg.Connection, asked: list[Question]) -> None:
    """Save the practice half in the database. The secret half never goes there."""
    conn.execute("TRUNCATE exam_searches, exam_marks")
    with conn.cursor() as cursor:
        with cursor.copy("COPY exam_searches (id, text) FROM STDIN") as copy:
            for question in asked:
                copy.write_row((question.id, question.text))
        with cursor.copy("COPY exam_marks (search, product, mark) FROM STDIN") as copy:
            for question in asked:
                for product, mark in question.marks.items():
                    copy.write_row((question.id, product, mark))


def questions(conn: psycopg.Connection) -> list[Question]:
    marks = defaultdict(dict)
    for search, product, mark in conn.execute("SELECT search, product, mark FROM exam_marks"):
        marks[search][product] = mark
    return [Question(number, text, marks[number])
            for number, text in conn.execute("SELECT id, text FROM exam_searches ORDER BY id")]


@dataclass(frozen=True)
class Result:
    """The marks for one search, from 0 to 1. None = can't be said, because nothing right exists."""
    search: int
    order: float | None      # NDCG: are the best products on top?
    found: float | None      # recall: how many of the right products are among the first ten?
    any_right: float | None  # 1 if at least one right product is there
    unmarked: int            # products among the first ten that nobody has marked
    order_known: float | None = None  # like order, but products nobody marked are skipped


def _sum_by_place(worths: list[float]) -> float:
    """Place 1 counts fully, place 2 63%, place 10 29%."""
    return sum(worth / math.log2(place + 1) for place, worth in enumerate(worths, 1))


def judge(question: Question, answer: list[int]) -> Result:
    """answer: product numbers, best first. Give more than ten, so that order_known can skip some."""
    marks = question.marks
    shown = answer[:FIRST]
    known = [WORTH[marks[product]] for product in answer if product in marks][:FIRST]
    worths = [WORTH[marks.get(product, WRONG)] for product in shown]
    # The best possible answer: all right products first, then the partly right ones.
    best = _sum_by_place(sorted((WORTH[mark] for mark in marks.values()), reverse=True)[:FIRST])
    right = sum(mark == RIGHT for mark in marks.values())
    hits = sum(marks.get(product) == RIGHT for product in shown)
    return Result(
        search=question.id,
        order=_sum_by_place(worths) / best if best else None,
        # With 50 right products, ten places can only show ten. So ten of ten is full marks.
        found=hits / min(FIRST, right) if right else None,
        any_right=float(hits > 0) if right else None,
        unmarked=sum(product not in marks for product in shown),
        order_known=_sum_by_place(known) / best if best else None,
    )


def measure(asked: list[Question], search: Callable[[str], list[int]]) -> list[Result]:
    """Ask every question. search gets a text and gives back product numbers, best first."""
    return [judge(question, search(question.text)) for question in asked]


@dataclass(frozen=True)
class Mark:
    value: float   # from 0 to 100
    margin: float  # with other searches of the same sort, the mark would probably be within +- this
    searches: int


def average(values: list[float | None]) -> Mark:
    known = [value * 100 for value in values if value is not None]
    margin = 1.96 * stdev(known) / math.sqrt(len(known)) if len(known) > 1 else 0.0
    return Mark(mean(known) if known else 0.0, margin, len(known))


def difference(new: list[Result], old: list[Result], what: str = "order") -> Mark:
    """How much better is the new search, on the same questions? If the margin is bigger than the
    value, the difference may be pure luck."""
    before = {result.search: getattr(result, what) for result in old}
    return average([getattr(result, what) - before[result.search]
                    for result in new if getattr(result, what) is not None])


def save(results: list[Result], file: Path) -> None:
    """No date inside: the same search gives exactly the same file."""
    rows = [json.dumps({key: round(value, 4) if isinstance(value, float) else value
                        for key, value in asdict(result).items()}) for result in results]
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("[\n" + ",\n".join(rows) + "\n]\n")
