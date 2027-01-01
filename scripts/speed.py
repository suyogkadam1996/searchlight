"""How many customers can search at the same time?

    python scripts/speed.py

1, 5 and 20 customers send one search after the other, without a break. About a minute.
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

from _start import need_meanings, open_shop
from psycopg_pool import ConnectionPool

from searchlight import exam
from searchlight.final import slow
from searchlight.shop import Shop

shop = open_shop()
need_meanings(shop.conn)
texts = [question.text for question in exam.questions(shop.conn)]

print(f"{'customers':>10}{'searches a second':>20}{'in the middle':>16}{'95 of 100 within':>19}")
with ConnectionPool(os.environ["DATABASE_URL"], min_size=5, max_size=5, kwargs={"autocommit": True}) as pool:
    def one(text: str) -> float:
        start = time.perf_counter()
        with pool.connection() as conn:
            Shop(conn, shop.model, speller=shop.speller).search(text)
        return (time.perf_counter() - start) * 1000

    one("warm up")
    for customers in (1, 5, 20):
        begin = time.perf_counter()
        with ThreadPoolExecutor(customers) as people:
            times = sorted(people.map(one, texts))
        taken = time.perf_counter() - begin
        print(f"{customers:>10}{len(texts) / taken:>20.0f}{times[len(times) // 2]:>13.0f} ms{slow(times):>16.0f} ms", flush=True)
