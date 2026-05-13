from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import DEFAULT_DB
from .models import Item


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_id TEXT NOT NULL,
  source_name TEXT NOT NULL,
  category TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  summary TEXT NOT NULL,
  published_at TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  score REAL NOT NULL,
  fingerprint TEXT NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_items_published_at ON items(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_items_score ON items(score DESC);
CREATE INDEX IF NOT EXISTS idx_items_source_id ON items(source_id);
CREATE VIRTUAL TABLE IF NOT EXISTS item_search USING fts5(title, summary, url, content='items', content_rowid='id');
"""


def connect(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def upsert_items(conn: sqlite3.Connection, items: list[Item]) -> tuple[int, int]:
    inserted = 0
    skipped = 0
    for item in items:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO items (
              source_id, source_name, category, title, url, summary,
              published_at, fetched_at, score, fingerprint
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.source_id,
                item.source_name,
                item.category,
                item.title,
                item.url,
                item.summary,
                _dt_to_text(item.published_at),
                _dt_to_text(item.fetched_at),
                item.score,
                item.fingerprint,
            ),
        )
        if cur.rowcount:
            row_id = cur.lastrowid
            conn.execute(
                "INSERT INTO item_search(rowid, title, summary, url) VALUES (?, ?, ?, ?)",
                (row_id, item.title, item.summary, item.url),
            )
            inserted += 1
        else:
            skipped += 1
    conn.commit()
    return inserted, skipped


def list_items(
    conn: sqlite3.Connection,
    days: int = 3,
    limit: int | None = 50,
) -> list[sqlite3.Row]:
    sql = """
        SELECT * FROM items
        WHERE julianday(published_at) >= julianday('now', ?)
        ORDER BY score DESC, published_at DESC
    """
    params: list[object] = [f"-{days} days"]
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return list(conn.execute(sql, params))


def search_items(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            """
            SELECT items.*
            FROM item_search
            JOIN items ON items.id = item_search.rowid
            WHERE item_search MATCH ?
            ORDER BY items.score DESC, items.published_at DESC
            LIMIT ?
            """,
            (query, limit),
        )
    )


def row_to_dict(row: sqlite3.Row) -> dict[str, object]:
    return {
        "id": row["id"],
        "source_id": row["source_id"],
        "source_name": row["source_name"],
        "category": row["category"],
        "title": row["title"],
        "url": row["url"],
        "summary": row["summary"],
        "published_at": row["published_at"],
        "fetched_at": row["fetched_at"],
        "score": row["score"],
    }


def _dt_to_text(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()
