from __future__ import annotations

import email.utils
import html
import re
import socket
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from .config import AppConfig, Source
from .models import Item, utcnow
from .scoring import fingerprint, score_item


socket.setdefaulttimeout(20)
TAG_RE = re.compile(r"<[^>]+>")


def fetch_source(source: Source, config: AppConfig) -> list[Item]:
    fetched_at = utcnow()
    body = _http_get(source.url)
    if source.type in {"rss", "atom"}:
        entries = _parse_feed(body)
    else:
        entries = [_parse_webpage(body, source.url)]

    items: list[Item] = []
    for entry in entries:
        title = clean_text(entry.get("title", ""))
        url = entry.get("url", "").strip() or source.url
        if not title or not url:
            continue
        summary = clean_text(entry.get("summary", ""))
        published_at = parse_date(entry.get("published_at", "")) or fetched_at
        item_score = score_item(
            title=title,
            summary=summary,
            published_at=published_at,
            fetched_at=fetched_at,
            source=source,
            keywords=config.keywords,
            half_life_hours=config.half_life_hours,
        )
        items.append(
            Item(
                source_id=source.id,
                source_name=source.name,
                category=source.category,
                title=title,
                url=url,
                summary=summary,
                published_at=published_at,
                fetched_at=fetched_at,
                score=item_score,
                fingerprint=fingerprint(title, url),
            )
        )
    return items


def _http_get(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "xinyuan-scan/0.1 (+local agent research)",
            "Accept": "application/rss+xml, application/atom+xml, text/xml, text/html, */*",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def _parse_feed(body: bytes) -> list[dict[str, str]]:
    root = ET.fromstring(body)
    if _strip_ns(root.tag) == "rss":
        channel = root.find("{*}channel")
        if channel is None:
            channel = root.find("channel")
        if channel is None:
            return []
        items = channel.findall("{*}item")
        if not items:
            items = channel.findall("item")
        return [_parse_rss_item(item) for item in items]
    if _strip_ns(root.tag) == "feed":
        return [_parse_atom_entry(entry) for entry in root.findall("{*}entry")]
    return []


def _parse_rss_item(item: ET.Element) -> dict[str, str]:
    title = _child_text_ns(item, "title")
    link = _child_text_ns(item, "link")
    # Some RSS feeds put link in an href attribute (rare), or in a child text node.
    if not link:
        link_node = item.find("{*}link")
        if link_node is None:
            link_node = item.find("link")
        if link_node is not None:
            link = link_node.attrib.get("href", "") or (link_node.text or "").strip()
    guid = _child_text_ns(item, "guid")
    return {
        "title": title,
        "url": link or guid,
        "summary": _child_text_ns(item, "description"),
        "published_at": _child_text_ns(item, "pubDate") or _child_text_ns(item, "updated"),
    }


def _parse_atom_entry(entry: ET.Element) -> dict[str, str]:
    link = ""
    for node in entry.findall("{*}link"):
        if node.attrib.get("rel", "alternate") == "alternate" and node.attrib.get("href"):
            link = node.attrib["href"]
            break
    return {
        "title": _child_text(entry, "{*}title"),
        "url": link or _child_text(entry, "{*}id"),
        "summary": _child_text(entry, "{*}summary") or _child_text(entry, "{*}content"),
        "published_at": _child_text(entry, "{*}published") or _child_text(entry, "{*}updated"),
    }


def _parse_webpage(body: bytes, url: str) -> dict[str, str]:
    text = body.decode("utf-8", errors="ignore")
    match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    title = html.unescape(match.group(1).strip()) if match else url
    return {"title": title, "url": url, "summary": "", "published_at": ""}


def _child_text(parent: ET.Element, tag: str) -> str:
    node = parent.find(tag)
    if node is None or node.text is None:
        return ""
    return node.text


def _child_text_ns(parent: ET.Element, tag: str) -> str:
    """Return child text, trying namespace-wildcard first, then bare tag."""
    node = parent.find(f"{{*}}{tag}")
    if node is None:
        node = parent.find(tag)
    if node is None or node.text is None:
        return ""
    return node.text


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def clean_text(value: str) -> str:
    value = html.unescape(value or "")
    value = TAG_RE.sub(" ", value)
    return " ".join(value.split())


def parse_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        parsed = None
    if parsed is not None:
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
