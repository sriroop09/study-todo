"""SQLite connection and schema."""
import os
import sqlite3
import sys

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    colour      TEXT NOT NULL,
    icon        TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    notes           TEXT,
    category_id     INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    priority        TEXT CHECK(priority IN ('high','medium','low')) DEFAULT 'medium',
    due_date        TEXT,
    status          TEXT CHECK(status IN ('pending','done')) DEFAULT 'pending',
    parent_id       INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
    recurrence      TEXT,
    est_minutes     INTEGER,
    actual_minutes  INTEGER DEFAULT 0,
    position        INTEGER DEFAULT 0,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at    TEXT
);

CREATE TABLE IF NOT EXISTS exams (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    title       TEXT NOT NULL,
    exam_date   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS focus_sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id      INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
    started_at   TEXT NOT NULL,
    duration_min INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS attendance (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER REFERENCES categories(id) ON DELETE CASCADE,
    date        TEXT NOT NULL,
    present     INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due_date);
"""

DEFAULT_CATEGORIES = [("DSA", "#F7B7B7"), ("OS", "#B5D8F0"), ("DBMS", "#BDE3C3")]


def app_dir() -> str:
    """Folder the app runs from; works both from source and as a PyInstaller exe."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_db_path() -> str:
    return os.path.join(app_dir(), "data", "todo.db")


def connect(path: str | None = None) -> sqlite3.Connection:
    """Open a connection (use ':memory:' for tests) and make sure the schema exists."""
    path = path or default_db_path()
    if path != ":memory:":
        os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    init_db(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        conn.executemany("INSERT INTO categories(name, colour) VALUES (?, ?)", DEFAULT_CATEGORIES)
    conn.commit()
