from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Item:
    source_id: str
    source_name: str
    category: str
    title: str
    url: str
    summary: str
    published_at: datetime
    fetched_at: datetime
    score: float
    fingerprint: str


def utcnow() -> datetime:
    return datetime.now(timezone.utc)

