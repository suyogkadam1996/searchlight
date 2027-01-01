"""Copy the finished shop to a database on the internet. About 5 minutes, only once.

    python scripts/copy_online.py            asks for the address of the online database
    python scripts/copy_online.py --again    copies everything again

Why copy? Making the meanings took 20 minutes here. The small free server of the web app would need hours.
"""

import getpass
import os
import sys
import time

import psycopg
from _start import connect_to_shop, need_meanings

from searchlight import catalogue, meaning
from searchlight.demo import direct

TABLES = {"products": "", "words": "", "product_facets": "", "spellings": "", "suggestions": "",
          "meanings": f"WHERE recipe = '{meaning.RECIPE}'"}

here = connect_to_shop()
need_meanings(here)
address = os.environ.get("ONLINE_DATABASE_URL") or getpass.getpass(
    "Paste the address of the online database and press Enter (you won't see it): ")
if not address.strip().startswith(("postgresql://", "postgres://")):
    sys.exit("This is no database address. It starts with postgresql://")
try:
    online = psycopg.connect(direct(address.strip()), autocommit=True, connect_timeout=30)
except psycopg.Error:
    sys.exit("The online database doesn't answer. Is the address complete? Nothing was copied.")
same_place = "SELECT current_database(), inet_server_addr()::text, inet_server_port(), pg_postmaster_start_time()"
if here.execute(same_place).fetchone() == online.execute(same_place).fetchone():
    sys.exit("This is the address of the database on this computer. Nothing was copied.")
catalogue.make_tables(online)


def count(conn: psycopg.Connection, table: str) -> int:
    return conn.execute(f"SELECT count(*) FROM {table} {TABLES[table]}").fetchone()[0]


start = time.perf_counter()
for table, only in TABLES.items():
    number = count(here, table)
    if count(online, table) == number and "--again" not in sys.argv:
        print(f"{table:<16}{number:>9,} rows, already there")
        continue
    print(f"{table:<16}{number:>9,} rows ...", end="", flush=True)
    # All or nothing for each table. If the connection breaks, start again: finished tables are skipped.
    with online.transaction():
        online.execute(f"TRUNCATE {table}")
        with here.cursor().copy(f"COPY (SELECT * FROM {table} {only}) TO STDOUT (FORMAT BINARY)") as source, \
                online.cursor().copy(f"COPY {table} FROM STDIN (FORMAT BINARY)") as target:
            for piece in source:
                target.write(piece)
    print(" copied", flush=True)
online.execute("ANALYZE")
size = online.execute("SELECT pg_size_pretty(pg_database_size(current_database()))").fetchone()[0]
print(f"Ready in {time.perf_counter() - start:.0f} seconds. The online database now has {size}.")
