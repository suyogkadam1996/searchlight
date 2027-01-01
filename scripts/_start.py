"""Shared by the scripts: find the project, connect to the database."""

import os
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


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
        if conn.execute("SELECT EXISTS (SELECT FROM words)").fetchone()[0]:
            return conn
    except psycopg.errors.UndefinedTable:
        pass
    sys.exit("The shop is still empty. Type: python scripts/setup_database.py")
