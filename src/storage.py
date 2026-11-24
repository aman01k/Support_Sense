"""Ticket storage in a SQLite database (Phase 2; Phase 1 used a CSV file).

SQLite is a real SQL database stored in one file (data/tickets.db). It handles
several users saving at the same time, which a CSV file cannot do safely.
It is built into Python, so nothing extra needs to be installed.
"""
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.routing import route_ticket

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_FILE = DATA_DIR / "tickets.db"
OLD_CSV_FILE = DATA_DIR / "tickets.csv"   # Phase 1 storage, imported once if present

COLUMNS = [
    "ticket_id", "created_at", "text", "category", "confidence", "needs_review",
    "sentiment", "sentiment_score", "urgency", "urgency_reason",
    "team", "sla_hours", "alert", "route_reason",
]
URGENCY_ORDER = ["High", "Medium", "Low"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    text            TEXT NOT NULL,
    category        TEXT,
    confidence      REAL,
    needs_review    INTEGER,
    sentiment       TEXT,
    sentiment_score REAL,
    urgency         TEXT,
    urgency_reason  TEXT,
    team            TEXT,
    sla_hours       INTEGER,
    alert           INTEGER,
    route_reason    TEXT
)
"""
INSERT = f"INSERT INTO tickets ({', '.join(COLUMNS[1:])}) VALUES ({', '.join('?' * (len(COLUMNS) - 1))})"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE)
    conn.execute(SCHEMA)
    return conn


def _import_old_csv(conn: sqlite3.Connection) -> None:
    """Move tickets saved by the Phase 1 CSV version into the database, once."""
    if not OLD_CSV_FILE.exists() or conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]:
        return
    old = pd.read_csv(OLD_CSV_FILE)
    rows = []
    for r in old.to_dict("records"):
        r.update(route_ticket(r["category"], r["urgency"], r["urgency_reason"], bool(r["needs_review"])))
        rows.append(tuple(r[c] for c in COLUMNS[1:]))
    conn.executemany(INSERT, rows)
    conn.commit()
    OLD_CSV_FILE.rename(OLD_CSV_FILE.with_suffix(".csv.imported"))


def load_tickets() -> pd.DataFrame:
    with _connect() as conn:
        _import_old_csv(conn)
        df = pd.read_sql_query("SELECT * FROM tickets", conn)
    if df.empty:
        return pd.DataFrame(columns=COLUMNS)
    df["created_at"] = pd.to_datetime(df["created_at"])
    df["needs_review"] = df["needs_review"].astype(bool)
    df["alert"] = df["alert"].astype(bool)
    # Sort: High first, then newest first
    df["urgency"] = pd.Categorical(df["urgency"], categories=URGENCY_ORDER, ordered=True)
    return df.sort_values(["urgency", "created_at"], ascending=[True, False])


def save_tickets(results: list[dict]) -> None:
    """Insert analysed tickets into the database."""
    now = datetime.now().replace(microsecond=0).isoformat(sep=" ")
    rows = [tuple(now if c == "created_at" else r[c] for c in COLUMNS[1:]) for r in results]
    with _connect() as conn:
        conn.executemany(INSERT, rows)


def clear_tickets() -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM tickets")
