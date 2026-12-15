"""SQLite-хранилище ContentFactory. Одна база без ORM: просто развернуть и легко читать."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
DB_PATH = DATA_DIR / "contentfactory.sqlite3"
MEDIA_DIR = DATA_DIR / "media"
TZ = timezone(timedelta(hours=int(os.getenv("TZ_OFFSET", "3"))))  # Москва

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS rubrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, color TEXT NOT NULL, share INTEGER DEFAULT 20,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, body TEXT NOT NULL, tags TEXT DEFAULT '',
    kind TEXT DEFAULT 'fact', uses INTEGER DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    rubric_id INTEGER REFERENCES rubrics(id),
    format TEXT NOT NULL DEFAULT 'guide',
    keywords TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'idea',     -- idea | draft | review | approved | scheduled | published | failed
    publish_at TEXT,
    body TEXT DEFAULT '',                     -- основная статья, markdown
    meta TEXT DEFAULT '{}',                   -- seo_title, description, slug, faq, sources, engine
    cover TEXT,                               -- путь к обложке в /media
    cover_style TEXT DEFAULT 'photo',
    quality TEXT DEFAULT '{}',
    author TEXT DEFAULT 'AI',
    review_token TEXT,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_items_pub ON items(publish_at);

CREATE TABLE IF NOT EXISTS variants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    channel TEXT NOT NULL,                    -- site | telegram | vk | zen
    text TEXT NOT NULL DEFAULT '',
    enabled INTEGER DEFAULT 1,
    status TEXT DEFAULT 'pending',            -- pending | published | failed
    url TEXT, published_at TEXT, error TEXT,
    stats TEXT DEFAULT '{}',                  -- views, reactions, shares, clicks
    UNIQUE(item_id, channel)
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    author TEXT NOT NULL, kind TEXT DEFAULT 'comment',   -- comment | approve | changes | system
    text TEXT NOT NULL, created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS publish_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER, channel TEXT NOT NULL, action TEXT NOT NULL,
    payload TEXT, status TEXT NOT NULL, response TEXT, created_at TEXT NOT NULL
);
"""


def now() -> datetime:
    return datetime.now(TZ).replace(microsecond=0)


def iso(dt: datetime | None = None) -> str:
    return (dt or now()).astimezone(TZ).replace(microsecond=0).isoformat()


def parse(s: str) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)


def connect() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            MEDIA_DIR.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.execute("PRAGMA foreign_keys=ON")
            _conn.executescript(SCHEMA)
        return _conn


def reset() -> None:
    """Удалить все данные (для «Сбросить демо» и тестов)."""
    with _lock:
        c = connect()
        for t in ("publish_log", "comments", "variants", "items", "facts", "rubrics", "settings"):
            c.execute(f"DELETE FROM {t}")
        c.execute("DELETE FROM sqlite_sequence")
        c.commit()
    for f in MEDIA_DIR.glob("*"):
        if f.is_file() and not f.name.startswith("stock_"):
            f.unlink()


def q(sql: str, params: tuple | list = ()) -> list[dict]:
    with _lock:
        return [dict(r) for r in connect().execute(sql, params).fetchall()]


def one(sql: str, params: tuple | list = ()) -> dict | None:
    rows = q(sql, params)
    return rows[0] if rows else None


def ex(sql: str, params: tuple | list = ()) -> int:
    with _lock:
        c = connect()
        cur = c.execute(sql, params)
        c.commit()
        return cur.lastrowid


def j(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def unj(v, default=None):
    if v in (None, ""):
        return default
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return default


def get(key: str, default=None):
    r = one("SELECT value FROM settings WHERE key=?", (key,))
    return unj(r["value"], default) if r else default


def put(key: str, value) -> None:
    ex("INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
       (key, j(value)))
