from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime

from .config import Source


WORD_RE = re.compile(r"\w+", re.UNICODE)


def fingerprint(title: str, url: str) -> str:
    normalized_title = " ".join(WORD_RE.findall(title.lower()))
    normalized_url = url.split("#", 1)[0].split("?", 1)[0].rstrip("/")
    raw = f"{normalized_title}|{normalized_url}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def score_item(
    title: str,
    summary: str,
    published_at: datetime,
    fetched_at: datetime,
    source: Source,
    keywords: list[str],
    half_life_hours: float,
) -> float:
    text = f"{title}\n{summary}".lower()
    keyword_hits = sum(1 for keyword in keywords if keyword.lower() in text)
    keyword_boost = min(keyword_hits * 0.16, 1.6)
    age_hours = max((fetched_at - published_at).total_seconds() / 3600, 0)
    freshness = math.pow(0.5, age_hours / max(half_life_hours, 1))
    return round((1.0 + keyword_boost) * freshness * source.weight, 4)

