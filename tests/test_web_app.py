"""The web app: Streamlit runs the real pages on a real database. Only the model is a stand-in."""

import os
from pathlib import Path

import psycopg_pool
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from test_meaning import StandIn, model  # noqa: F401  (a fixture)

from searchlight import demo, meaning
from searchlight.users import User, save_user, sign_in

APP = str(Path(__file__).resolve().parent.parent / "ui" / "app.py")


@pytest.fixture(autouse=True)
def address(conn, model, monkeypatch):  # noqa: F811
    address = os.environ["DATABASE_URL"].rpartition("/")[0] + "/searchlight_test"
    monkeypatch.setenv("DATABASE_URL", address)
    monkeypatch.setattr(meaning, "BgeSmall", StandIn)
    monkeypatch.setattr(demo, "EXAMPLES", ["telly", "oak chiar", "OR-3", "purple elephant", "<b>*oak*</b> chair"])
    monkeypatch.setattr("searchlight.spelling.COMMON", 1)
    conn.execute("TRUNCATE search_log")
    # Streamlit's test tool (not the browser) only accepts texts that are also suggestions.
    for text in ("oak chair", "telly", "oak chiar"):
        conn.execute("INSERT INTO suggestions VALUES (%s, 9) ON CONFLICT DO NOTHING", (text,))
    st.cache_resource.clear()
    yield address
    st.cache_resource.clear()


def click(app, label):
    next(b for b in app.button if label in b.label).click().run(timeout=60)
    assert not app.exception, app.exception
    return app


def start(name="Clara"):
    return click(AppTest.from_file(APP, default_timeout=60).run(), f"Sign in as {name}")


def text_of(app) -> str:
    kinds = ("title", "markdown", "info", "error", "warning", "caption", "subheader")
    return "\n".join([*(e.value for kind in kinds for e in getattr(app, kind)), *(e.label for e in app.expander),
                      *(f"{e.label}: {e.value}" for e in app.metric)]).replace("\\", "")


def test_wrong_password():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.text_input[0].input("clara@hotel-seeblick.example")
    app.text_input[1].input("wrong")
    click(app, "Sign in")
    assert "Wrong email or password" in text_of(app)
    assert "online shop" not in [e.value for e in app.title]


def test_the_first_page_shows_what_the_shop_sells():
    app = start()
    assert "Furniture" in text_of(app) and "3 products" in text_of(app)
    assert any("Dining Tables" in b.label for b in app.button)
    assert "oak chair" in app.selectbox[0].options


def test_clara_searches_by_meaning_and_lena_sees_it():
    app = click(start(), "telly")
    assert "Tv stand" in text_of(app)
    assert "No product has the word “telly”" in text_of(app)
    click(app, "This one!")
    assert "Chosen" in text_of(app)
    app = click(click(app, "Back to all"), "oak chiar")
    assert "Showing results for **oak chair**" in text_of(app)
    app = click(click(app, "Sign out"), "Sign in as Lena")
    assert "**2 searches** in your visit. In **1**" in text_of(app)
    typed = app.dataframe[-1].value
    assert list(typed["Customer typed"]) == ["oak chiar", "telly"]
    assert list(typed["Chosen"]) == ["nothing", "place 1"]


def test_insisting_on_the_typed_words():
    app = click(click(start(), "oak chiar"), "instead")
    assert "Showing results for" not in text_of(app)
    assert "“chiar”" in text_of(app)


def test_filters():
    app = click(start(), "telly")
    before = sum("This one!" in b.label for b in app.button)
    app.checkbox(key="material=Wood").check().run(timeout=60)
    assert before == 8 and sum("This one!" in b.label for b in app.button) == 2
    click(app, "Remove all")
    assert sum("This one!" in b.label for b in app.button) == 8


def test_article_number():
    app = click(start(), "OR-3")
    assert sum("This one!" in b.label for b in app.button) == 1


def test_what_people_type_is_shown_as_text():
    app = click(start(), "<b>")
    shown = "\n".join(e.value for e in app.markdown) + "\n".join(e.value for e in app.caption)
    assert "<b>" not in shown.replace("\\<b\\>", "")


def test_lena_sees_the_marks_and_compares():
    app = start("Lena")
    assert "Searches that show a right product: 90 of 100" in text_of(app)
    assert "❌ Is the shop at least 5 points better" in text_of(app)
    app.text_input(key="compare").input("telly").run(timeout=60)
    assert "Nothing found" in text_of(app) and "Tv stand" in text_of(app)
    assert not app.exception


def test_every_visit_is_separate():
    click(start(), "telly")
    app = start("Lena")
    assert "Nobody has searched yet" in text_of(app)


def test_an_empty_shop_says_so(conn, monkeypatch):
    with conn.transaction(force_rollback=True):
        conn.execute("CREATE TEMP TABLE words (word text)")  # hides the real one
        assert demo.prepare(conn) is False


def test_a_broken_database_shows_no_address(monkeypatch):
    class Impatient(psycopg_pool.ConnectionPool):
        def __init__(self, *args, **options):
            super().__init__(*args, **{**options, "timeout": 1})

    monkeypatch.setenv("DATABASE_URL", "postgresql://somebody:secret@localhost:1/nothing")
    monkeypatch.setattr(psycopg_pool, "ConnectionPool", Impatient)
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert "doesn't answer" in text_of(app) and "secret" not in text_of(app)


# Sign-in and log

def test_passwords_are_never_stored_as_they_are(conn):
    save_user(conn, User("a@b.example", "A", "customer"), "my password")
    stored = conn.execute("SELECT password_hash FROM users WHERE email = 'a@b.example'").fetchone()[0]
    assert "my password" not in stored
    assert sign_in(conn, " A@b.example ", "my password").name == "A"
    assert sign_in(conn, "a@b.example", "other") is None is sign_in(conn, "nobody@b.example", "my password")


def test_searches_are_forgotten_after_a_day(conn):
    conn.execute("INSERT INTO search_log (visit, typed, unknown, found, at) VALUES ('v', 'old', '{}', 0, now() - interval '2 days'),"
                 " ('v', 'new', '{}', 0, now())")
    demo.prepare(conn)
    assert [search.typed for search in demo.searches(conn, "v")] == ["new"]


def test_the_direct_address():
    assert demo.direct("postgresql://u:p@ep-x-pooler.eu.neon.tech/db") == "postgresql://u:p@ep-x.eu.neon.tech/db"
