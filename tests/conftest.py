"""Shared by the tests: a fresh database with the tiny shop, separate from the real one."""

import os

import psycopg
import pytest
import small_shop

from searchlight import catalogue, filters, index, spelling, suggestions


@pytest.fixture(scope="session")
def products(tmp_path_factory):
    return list(catalogue.read(small_shop.write(tmp_path_factory.mktemp("shop") / "product.csv")))


@pytest.fixture(scope="session")
def conn(products):
    main = os.environ["DATABASE_URL"]
    with psycopg.connect(main, autocommit=True) as conn:
        conn.execute("DROP DATABASE IF EXISTS searchlight_test WITH (FORCE)")
        conn.execute("CREATE DATABASE searchlight_test")
    with psycopg.connect(main.rpartition("/")[0] + "/searchlight_test", autocommit=True) as conn:
        catalogue.make_tables(conn)
        catalogue.save(conn, products)
        for part in (index, filters, spelling, suggestions):
            part.build(conn, products)
        yield conn
