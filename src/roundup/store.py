"""SQLite storage for sources and aggregated items (with dedupe)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .models import Item, Source

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    name   TEXT PRIMARY KEY,
    url    TEXT NOT NULL,
    kind   TEXT NOT NULL DEFAULT 'rss',
    config TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    source     TEXT NOT NULL,
    guid       TEXT NOT NULL,
    title      TEXT NOT NULL DEFAULT '',
    url        TEXT NOT NULL DEFAULT '',
    summary    TEXT NOT NULL DEFAULT '',
    published  TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL,
    UNIQUE (source, guid)
);
CREATE INDEX IF NOT EXISTS idx_items_fetched ON items (fetched_at DESC);
"""


class Store:
    def __init__(self, path: str | Path = "roundup.db") -> None:
        self.path = str(path)
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    # --- sources -----------------------------------------------------------
    def add_source(self, source: Source) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO sources (name, url, kind, config) VALUES (?, ?, ?, ?)
                   ON CONFLICT(name) DO UPDATE SET url=excluded.url,
                       kind=excluded.kind, config=excluded.config""",
                (source.name, source.url, source.kind, json.dumps(source.config)),
            )

    def sources(self) -> list[Source]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM sources ORDER BY name").fetchall()
        return [Source(r["name"], r["url"], r["kind"], json.loads(r["config"])) for r in rows]

    def get_source(self, name: str) -> Source | None:
        with self._connect() as conn:
            r = conn.execute("SELECT * FROM sources WHERE name = ?", (name,)).fetchone()
        return Source(r["name"], r["url"], r["kind"], json.loads(r["config"])) if r else None

    def delete_source(self, name: str) -> bool:
        """Remove a source and its items. Returns True if the source existed."""
        with self._connect() as conn:
            conn.execute("DELETE FROM items WHERE source = ?", (name,))
            cur = conn.execute("DELETE FROM sources WHERE name = ?", (name,))
            return cur.rowcount > 0

    # --- items -------------------------------------------------------------
    def add_items(self, source_name: str, items: list[Item]) -> int:
        """Insert items, skipping ones already seen. Returns how many were new."""
        now = datetime.now(timezone.utc).isoformat()
        inserted = 0
        with self._connect() as conn:
            for it in items:
                cur = conn.execute(
                    """INSERT OR IGNORE INTO items
                       (source, guid, title, url, summary, published, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (source_name, it.guid, it.title, it.url, it.summary, it.published, now),
                )
                inserted += cur.rowcount  # 1 if inserted, 0 if a duplicate
        return inserted

    def recent(self, limit: int = 20, *, source: str | None = None) -> list[Item]:
        query = "SELECT * FROM items"
        params: list = []
        if source:
            query += " WHERE source = ?"
            params.append(source)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_item(r) for r in rows]

    def item_count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]

    @staticmethod
    def _row_to_item(r: sqlite3.Row) -> Item:
        return Item(guid=r["guid"], title=r["title"], url=r["url"], summary=r["summary"],
                    published=r["published"], source=r["source"])
