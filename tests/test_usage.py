from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from xinyuan_scan.usage import collect_claude_usage, collect_codex_usage, estimate_cost_usd, summarize_usage


class UsageTests(unittest.TestCase):
    def test_collect_codex_usage_from_completed_sse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "logs.sqlite"
            with sqlite3.connect(db) as conn:
                conn.execute(
                    "create table logs (id integer primary key, ts integer not null, ts_nanos integer not null, level text not null, target text not null, feedback_log_body text, estimated_bytes integer not null default 0)"
                )
                event = {
                    "type": "response.completed",
                    "response": {
                        "id": "resp_1",
                        "model": "gpt-5.5",
                        "created_at": 1778650000,
                        "completed_at": 1778650001,
                        "usage": {
                            "input_tokens": 100,
                            "input_tokens_details": {"cached_tokens": 80},
                            "output_tokens": 12,
                            "output_tokens_details": {"reasoning_tokens": 4},
                            "total_tokens": 112,
                        },
                    },
                }
                conn.execute(
                    "insert into logs (ts, ts_nanos, level, target, feedback_log_body) values (?, ?, ?, ?, ?)",
                    (1778650001, 0, "INFO", "codex_api::sse::responses", "SSE event: " + json.dumps(event)),
                )

            records = collect_codex_usage(db, days=None)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].source, "codex")
            self.assertEqual(records[0].model, "gpt-5.5")
            self.assertEqual(records[0].cached_tokens, 80)
            self.assertEqual(records[0].reasoning_tokens, 4)
            self.assertEqual(records[0].total_tokens, 112)

    def test_collect_claude_usage_dedupes_message_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects" / "sample"
            projects.mkdir(parents=True)
            path = projects / "session.jsonl"
            entry = {
                "type": "assistant",
                "timestamp": "2026-05-13T05:00:00.000Z",
                "cwd": "/tmp/project-a",
                "message": {
                    "id": "msg_1",
                    "model": "deepseek-v4-pro",
                    "usage": {
                        "input_tokens": 10,
                        "cache_creation_input_tokens": 3,
                        "cache_read_input_tokens": 7,
                        "output_tokens": 5,
                    },
                },
            }
            path.write_text(json.dumps(entry) + "\n" + json.dumps(entry) + "\n", encoding="utf-8")

            records = collect_claude_usage(Path(tmp) / "projects", days=None)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].source, "claude")
            self.assertEqual(records[0].model, "deepseek-v4-pro")
            self.assertEqual(records[0].project, "/tmp/project-a")
            self.assertEqual(records[0].cached_tokens, 10)
            self.assertEqual(records[0].total_tokens, 25)

            filtered = collect_claude_usage(Path(tmp) / "projects", days=None, project_filter="project-a")
            self.assertEqual(len(filtered), 1)
            filtered_out = collect_claude_usage(Path(tmp) / "projects", days=None, project_filter="other")
            self.assertEqual(filtered_out, [])

    def test_summarize_usage_groups_by_source_model_and_day(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects" / "sample"
            projects.mkdir(parents=True)
            path = projects / "session.jsonl"
            path.write_text(
                json.dumps(
                    {
                        "type": "assistant",
                        "timestamp": datetime(2026, 5, 13, tzinfo=timezone.utc).isoformat(),
                        "message": {
                            "id": "msg_2",
                            "model": "deepseek-v4-flash",
                            "usage": {"input_tokens": 4, "output_tokens": 6},
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            records = collect_claude_usage(Path(tmp) / "projects", days=None)
            summary = summarize_usage(records, days=None)
            self.assertEqual(summary["totals"]["requests"], 1)
            self.assertEqual(summary["by_source"]["claude"]["total_tokens"], 10)
            self.assertEqual(summary["by_source"]["claude"]["cache_efficiency"], 0)
            self.assertEqual(summary["by_model"]["deepseek-v4-flash"]["requests"], 1)
            self.assertIn("by_project", summary)
            self.assertIn("2026-05-13", summary["by_day"])

    def test_estimated_cost_uses_model_price_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects" / "sample"
            projects.mkdir(parents=True)
            path = projects / "session.jsonl"
            path.write_text(
                json.dumps(
                    {
                        "type": "assistant",
                        "timestamp": "2026-05-13T05:00:00.000Z",
                        "message": {
                            "id": "msg_3",
                            "model": "deepseek-v4-flash",
                            "usage": {
                                "input_tokens": 1_000_000,
                                "cache_read_input_tokens": 500_000,
                                "output_tokens": 1_000_000,
                            },
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            records = collect_claude_usage(Path(tmp) / "projects", days=None)
            self.assertEqual(estimate_cost_usd(records[0]), 0.322)


if __name__ == "__main__":
    unittest.main()
