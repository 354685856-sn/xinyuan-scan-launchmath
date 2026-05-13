from __future__ import annotations

import unittest
from datetime import datetime, timezone

from xinyuan_scan.config import parse_config
from xinyuan_scan.fetch import _parse_feed, clean_text, parse_date
from xinyuan_scan.report import build_daily_markdown
from xinyuan_scan.scoring import fingerprint, score_item


class CoreTests(unittest.TestCase):
    def test_parse_config(self) -> None:
        config = parse_config(
            """
sources:
  - id: test
    name: Test Feed
    url: https://example.com/feed.xml
    type: rss
    category: model
    weight: 1.2
scoring:
  half_life_hours: 24
  keywords:
    - agent
"""
        )
        self.assertEqual(config.sources[0].id, "test")
        self.assertEqual(config.sources[0].weight, 1.2)
        self.assertEqual(config.keywords, ["agent"])
        self.assertEqual(config.half_life_hours, 24)

    def test_clean_text(self) -> None:
        self.assertEqual(clean_text("<p>AI&nbsp;Agent</p>"), "AI Agent")

    def test_parse_atom_feed(self) -> None:
        entries = _parse_feed(
            b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2605.00001v1</id>
    <updated>2026-05-10T12:00:00Z</updated>
    <published>2026-05-10T12:00:00Z</published>
    <title>Agentic AI benchmark</title>
    <summary>A benchmark paper.</summary>
    <link href="http://arxiv.org/abs/2605.00001v1" rel="alternate" type="text/html"/>
  </entry>
</feed>"""
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["title"], "Agentic AI benchmark")
        self.assertEqual(entries[0]["url"], "http://arxiv.org/abs/2605.00001v1")

    def test_parse_date(self) -> None:
        parsed = parse_date("Tue, 07 May 2024 12:30:00 GMT")
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.tzinfo, timezone.utc)

    def test_fingerprint_ignores_tracking_query(self) -> None:
        first = fingerprint("New AI Model", "https://example.com/a?utm=1")
        second = fingerprint("New AI Model", "https://example.com/a")
        self.assertEqual(first, second)

    def test_score_prefers_keyword(self) -> None:
        source = parse_config(
            """
sources:
  - id: test
    name: Test
    url: https://example.com
    type: rss
    category: model
    weight: 1
scoring:
  half_life_hours: 72
  keywords:
    - agent
"""
        ).sources[0]
        now = datetime(2026, 5, 10, tzinfo=timezone.utc)
        base = score_item("Hello", "", now, now, source, ["agent"], 72)
        boosted = score_item("Agent release", "", now, now, source, ["agent"], 72)
        self.assertGreater(boosted, base)

    def test_daily_report_sections_categories(self) -> None:
        rows = [
            _row("community", "HN item 1", 9.0),
            _row("community", "HN item 2", 8.0),
            _row("paper", "Paper item", 1.0),
            _row("product", "Official item", 2.0),
        ]
        markdown = build_daily_markdown(rows, days=3, per_category_limit=1)
        self.assertIn("## 官方发布", markdown)
        self.assertIn("## 论文研究", markdown)
        self.assertIn("## 社区动态", markdown)
        self.assertIn("Official item", markdown)
        self.assertIn("Paper item", markdown)
        self.assertIn("HN item 1", markdown)
        self.assertNotIn("HN item 2", markdown)
        self.assertIn("展示条目：3", markdown)


def _row(category: str, title: str, score: float) -> dict[str, object]:
    return {
        "category": category,
        "title": title,
        "url": f"https://example.com/{title.replace(' ', '-').lower()}",
        "summary": "Summary",
        "source_name": "Test Source",
        "score": score,
        "published_at": "2026-05-10T00:00:00+00:00",
    }


if __name__ == "__main__":
    unittest.main()
