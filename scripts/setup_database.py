"""Download the catalogue (90 MB), save it, and build the index. Takes about two minutes.

    python scripts/setup_database.py            does nothing if everything is there already
    python scripts/setup_database.py --again    loads and builds everything again
"""

import sys
import tempfile
import time
from pathlib import Path

from _start import connect

from searchlight import catalogue, index

conn = connect()
catalogue.make_tables(conn)
ready = conn.execute("SELECT (SELECT count(*) FROM products), (SELECT count(*) FROM words)").fetchone()
if all(ready) and "--again" not in sys.argv:
    print(f"Already here: {ready[0]:,} products, {ready[1]:,} different words.")
    sys.exit()

start = time.perf_counter()
# The big file is only needed once, so it goes to a place that is emptied.
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "product.csv"
    print("1/3 Downloading the catalogue ...", flush=True)
    try:
        catalogue.download(file)
    except (OSError, ValueError) as problem:
        sys.exit(f"The download failed: {problem}\nNothing was changed. Try again.")
    print("2/3 Reading the products ...", flush=True)
    products = list(catalogue.read(file))
print("3/3 Building the index ...", flush=True)
# All or nothing: if something goes wrong, the old catalogue and index stay.
with conn.transaction():
    catalogue.save(conn, products)
    words = index.build(conn, products)
conn.execute("ANALYZE")
print(f"Ready: {len(products):,} products, {words:,} different words, {time.perf_counter() - start:.0f} seconds.")
