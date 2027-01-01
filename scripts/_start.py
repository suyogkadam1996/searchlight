"""Shared by the scripts: find the project, connect to the database."""

import contextlib
import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# The model's library talks a lot about downloads; only real problems are interesting.
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")


def connect() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL") or sys.exit("DATABASE_URL is not set. Type: source ~/.bashrc")
    try:
        return psycopg.connect(url, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError:
        sys.exit("Can't reach the database. Type: bash ~/searchlight/scripts/cloud_shell.sh")


def connect_to_shop() -> psycopg.Connection:
    """Like connect(), but the catalogue must be there already."""
    conn = connect()
    try:
        if conn.execute("SELECT EXISTS (SELECT FROM words) AND EXISTS (SELECT FROM pg_tables WHERE tablename = 'suggestions')").fetchone()[0]:
            return conn
    except psycopg.errors.UndefinedTable:
        pass
    sys.exit("The shop isn't ready yet. Type: python scripts/setup_database.py")


@contextlib.contextmanager
def _quiet():
    """The library below the model prints harmless warnings about the hardware, past Python."""
    sys.stderr.flush()
    normal, nowhere = os.dup(2), os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(nowhere, 2)
        yield
    finally:
        os.dup2(normal, 2)
        os.close(normal)
        os.close(nowhere)


def _load(load, name: str, size: int):
    from searchlight.meaning import MODELS
    # The library stores "Xenova/some-model" in a folder whose name contains "some-model".
    if not any(name in str(file) for file in MODELS.rglob("*.onnx")):
        print(f"Downloading a model ({size} MB), only this first time ...", flush=True)
    try:
        with _quiet():
            return load()
    except Exception as problem:  # the library raises many different kinds
        sys.exit(f"The model can't be loaded: {problem}\nIs the internet working? Try again in a minute.")


def load_model(**options):
    """The model that turns texts into numbers."""
    from searchlight.meaning import BgeSmall
    return _load(lambda: BgeSmall(folder=os.environ.get("SEARCHLIGHT_MODEL_FOLDER"), **options), "bge-small-en-v1.5", 67)


def load_judge(model: str | None = None, size: int = 150):
    """The model for the second look."""
    from searchlight.second_look import MODEL, MiniJudge
    name = model or MODEL
    return _load(lambda: MiniJudge(name, folder=os.environ.get("SEARCHLIGHT_JUDGE_FOLDER")), name.split("/")[1], size)


def need_meanings(conn, *recipes: str) -> None:
    from searchlight import meaning
    if not all(meaning.ready(conn, recipe) for recipe in recipes or [meaning.RECIPE]):
        every = " --all" if recipes else ""
        sys.exit(f"The meanings aren't complete yet. Type: python scripts/build_meanings.py{every}")


def open_shop(judge: bool = False):
    """The whole shop, as the customer gets it."""
    from searchlight import meaning
    from searchlight.shop import Shop
    conn = connect_to_shop()
    model = load_model() if meaning.ready(conn) else None
    return Shop(conn, model, load_judge() if judge and model else None)
