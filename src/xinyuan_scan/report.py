from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import datetime
from typing import Mapping


RowLike = sqlite3.Row | Mapping[str, object]


CATEGORY_LABELS = {
    "product": "官方发布",
    "model": "模型与工具",
    "paper": "论文研究",
    "community": "社区动态",
}

CATEGORY_ORDER = ["product", "model", "paper", "community"]


def build_daily_markdown(rows: list[RowLike], days: int, per_category_limit: int = 5) -> str:
    sections = _section_rows(rows, per_category_limit)
    shown_count = sum(len(section_rows) for _, section_rows in sections)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# AI 信源日报",
        "",
        f"- 生成时间：{now}",
        f"- 时间范围：最近 {days} 天",
        f"- 收录条目：{len(rows)}",
        f"- 展示条目：{shown_count}",
        "",
    ]

    for category, category_rows in sections:
        lines.extend([f"## {CATEGORY_LABELS.get(category, category)}", ""])
        for index, row in enumerate(category_rows, 1):
            summary = row["summary"]
            summary = str(summary)
            if len(summary) > 180:
                summary = summary[:177].rstrip() + "..."
            lines.append(f"{index}. [{row['title']}]({row['url']})")
            lines.append(f"   - 来源：{row['source_name']} | 分数：{row['score']}")
            if summary:
                lines.append(f"   - 摘要：{summary}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _section_rows(rows: list[RowLike], per_category_limit: int) -> list[tuple[str, list[RowLike]]]:
    grouped: dict[str, list[RowLike]] = defaultdict(list)
    for row in rows:
        grouped[str(row["category"])].append(row)

    sections: list[tuple[str, list[RowLike]]] = []
    ordered_categories = CATEGORY_ORDER + sorted(set(grouped) - set(CATEGORY_ORDER))
    for category in ordered_categories:
        category_rows = grouped.get(category, [])
        if not category_rows:
            continue
        category_rows = sorted(
            category_rows,
            key=lambda row: (float(row["score"]), str(row["published_at"])),
            reverse=True,
        )
        sections.append((category, category_rows[:per_category_limit]))
    return sections
