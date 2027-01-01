"""Download the catalogue (90 MB) and the exam (6 MB), save them, and build the index. About two minutes.

    python scripts/setup_database.py            does only what is missing
    python scripts/setup_database.py --again    loads and builds everything again
"""

import sys
import tempfile
import time
from pathlib import Path

from _start import connect

from searchlight import catalogue, exam, filters, index, spelling, suggestions

conn = connect()
catalogue.make_tables(conn)
again = "--again" in sys.argv


def count(table: str) -> int:
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def download(target: Path, *source: str) -> Path:
    try:
        catalogue.download(target, *source)
    except (OSError, ValueError) as problem:
        sys.exit(f"The download failed: {problem}\nNothing was changed. Try again.")
    return target


# The big files are only needed once, so they go to a place that is emptied.
with tempfile.TemporaryDirectory() as name:
    folder = Path(name)
    new_products = again or not (count("products") and count("words"))
    new_help = new_products or not (count("product_facets") and count("spellings") and count("suggestions"))
    if new_help:
        start = time.perf_counter()
        print("1/3 Downloading the catalogue ...", flush=True)
        file = download(folder / "product.csv")
        print("2/3 Reading the products ...", flush=True)
        products = list(catalogue.read(file))
        print("3/3 Building the index, filters and suggestions ...", flush=True)
        # All or nothing: if something goes wrong, everything stays as it was.
        with conn.transaction():
            if new_products:
                catalogue.save(conn, products)
                index.build(conn, products)
            for part in (filters, spelling, suggestions):
                part.build(conn, products)
        print(f"Done in {time.perf_counter() - start:.0f} seconds.")
    if again or not count("exam_marks"):
        print("Loading the practice half of the exam ...", flush=True)
        searches = download(folder / "query.csv", *exam.SEARCHES)
        marks = download(folder / "label.csv", *exam.MARKS)
        with conn.transaction():
            exam.load(conn, exam.read(searches, marks, exam.HALVES["practice"]))
conn.execute("ANALYZE")
print(f"Ready: {count('products'):,} products, {count('words'):,} different words, {count('suggestions'):,} suggestions, "
      f"{count('exam_searches')} practice searches with {count('exam_marks'):,} marks.")
