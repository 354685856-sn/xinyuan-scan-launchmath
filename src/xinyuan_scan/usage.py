from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


DEFAULT_CODEX_LOG_DB = Path.home() / ".codex" / "logs_2.sqlite"
DEFAULT_CLAUDE_PROJECTS = Path.home() / ".claude" / "projects"

# USD per 1M tokens. These are estimates for dashboard orientation, not billing records.
MODEL_PRICES_USD_PER_MTOKEN: dict[str, dict[str, float]] = {
    "gpt-5.5": {"input": 1.25, "cached": 0.125, "output": 10.0},
    "gpt-5.4": {"input": 1.25, "cached": 0.125, "output": 10.0},
    "gpt-5.4-mini": {"input": 0.25, "cached": 0.025, "output": 2.0},
    "gpt-5.3-codex": {"input": 1.25, "cached": 0.125, "output": 10.0},
    "deepseek-v4-pro": {"input": 0.55, "cached": 0.14, "output": 2.19},
    "deepseek-v4-flash": {"input": 0.07, "cached": 0.014, "output": 0.28},
    "qwen3.6-plus": {"input": 0.40, "cached": 0.10, "output": 1.20},
}


@dataclass(frozen=True)
class TokenRecord:
    source: str
    timestamp: datetime
    model: str
    project: str = "unknown"
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    total_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
            "date": self.timestamp.date().isoformat(),
            "model": self.model or "unknown",
            "project": self.project,
            "input_tokens": self.input_tokens,
            "cached_tokens": self.cached_tokens,
            "output_tokens": self.output_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": estimate_cost_usd(self),
        }


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return 0


def _parse_iso_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _cutoff(days: int | None) -> datetime | None:
    if not days:
        return None
    return datetime.now(timezone.utc) - timedelta(days=days)


def _within_days(timestamp: datetime, days: int | None) -> bool:
    cutoff = _cutoff(days)
    if cutoff is None:
        return True
    comparable = timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
    return comparable >= cutoff


def _json_from_sse_body(body: str) -> dict[str, Any] | None:
    marker = body.find("{")
    if marker < 0:
        return None
    try:
        value = json.loads(body[marker:])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def collect_codex_usage(
    db_path: Path = DEFAULT_CODEX_LOG_DB,
    days: int | None = None,
    project_filter: str | None = None,
) -> list[TokenRecord]:
    if not db_path.exists():
        return []

    records: list[TokenRecord] = []
    seen: set[str] = set()
    cutoff_ts = int(_cutoff(days).timestamp()) if _cutoff(days) else None
    where = "feedback_log_body like '%response.completed%' and feedback_log_body like '%\"usage\"%'"
    params: list[object] = []
    if cutoff_ts is not None:
        where += " and ts >= ?"
        params.append(cutoff_ts)

    uri = f"file:{db_path}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = conn.execute(
            f"select ts, feedback_log_body from logs where {where} order by ts desc",
            params,
        )
        for ts, body in rows:
            if not isinstance(body, str):
                continue
            event = _json_from_sse_body(body)
            response = event.get("response") if event else None
            if not isinstance(response, dict):
                continue
            response_id = str(response.get("id") or "")
            usage = response.get("usage")
            if not response_id or response_id in seen or not isinstance(usage, dict):
                continue
            seen.add(response_id)
            timestamp = datetime.fromtimestamp(
                _as_int(response.get("completed_at")) or _as_int(response.get("created_at")) or _as_int(ts),
                timezone.utc,
            )
            details = usage.get("input_tokens_details")
            output_details = usage.get("output_tokens_details")
            details = details if isinstance(details, dict) else {}
            output_details = output_details if isinstance(output_details, dict) else {}
            project = _codex_project_from_response(response)
            if project_filter and project_filter not in project:
                continue
            input_tokens = _as_int(usage.get("input_tokens"))
            cached_tokens = _as_int(details.get("cached_tokens"))
            output_tokens = _as_int(usage.get("output_tokens"))
            reasoning_tokens = _as_int(output_details.get("reasoning_tokens"))
            total_tokens = _as_int(usage.get("total_tokens")) or input_tokens + output_tokens
            if _within_days(timestamp, days):
                records.append(
                    TokenRecord(
                        source="codex",
                        timestamp=timestamp,
                        model=str(response.get("model") or "unknown"),
                        project=project,
                        input_tokens=input_tokens,
                        cached_tokens=cached_tokens,
                        output_tokens=output_tokens,
                        reasoning_tokens=reasoning_tokens,
                        total_tokens=total_tokens,
                    )
                )
    return records


def collect_claude_usage(
    projects_dir: Path = DEFAULT_CLAUDE_PROJECTS,
    days: int | None = None,
    project_filter: str | None = None,
) -> list[TokenRecord]:
    if not projects_dir.exists():
        return []

    records: list[TokenRecord] = []
    seen: set[tuple[str, str]] = set()
    for path in projects_dir.glob("**/*.jsonl"):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict) or entry.get("type") != "assistant":
                continue
            message = entry.get("message")
            if not isinstance(message, dict):
                continue
            usage = message.get("usage")
            message_id = str(message.get("id") or entry.get("uuid") or "")
            if not message_id or not isinstance(usage, dict):
                continue
            dedupe_key = (str(path), message_id)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            timestamp = _parse_iso_timestamp(entry.get("timestamp"))
            if timestamp is None or not _within_days(timestamp, days):
                continue
            project = _claude_project_from_entry(entry, path, projects_dir)
            if project_filter and project_filter not in project:
                continue
            input_tokens = _as_int(usage.get("input_tokens"))
            cache_creation = _as_int(usage.get("cache_creation_input_tokens"))
            cache_read = _as_int(usage.get("cache_read_input_tokens"))
            cached_tokens = cache_creation + cache_read
            output_tokens = _as_int(usage.get("output_tokens"))
            total_tokens = input_tokens + cached_tokens + output_tokens
            records.append(
                TokenRecord(
                    source="claude",
                    timestamp=timestamp,
                    model=str(message.get("model") or "unknown"),
                    project=project,
                    input_tokens=input_tokens,
                    cached_tokens=cached_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                )
            )
    return records


def summarize_usage(records: list[TokenRecord], days: int | None = None) -> dict[str, Any]:
    totals = _empty_bucket()
    by_source: dict[str, dict[str, int]] = defaultdict(_empty_bucket)
    by_model: dict[str, dict[str, int]] = defaultdict(_empty_bucket)
    by_project: dict[str, dict[str, int]] = defaultdict(_empty_bucket)
    by_day: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(_empty_bucket))

    for record in records:
        _add_record(totals, record)
        _add_record(by_source[record.source], record)
        _add_record(by_model[record.model or "unknown"], record)
        _add_record(by_project[record.project or "unknown"], record)
        _add_record(by_day[record.timestamp.date().isoformat()][record.source], record)

    project_options = sorted(by_project.keys())
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "days": days,
        "totals": totals,
        "by_source": dict(sorted(by_source.items())),
        "by_model": dict(sorted(by_model.items(), key=lambda item: item[1]["total_tokens"], reverse=True)),
        "by_project": dict(sorted(by_project.items(), key=lambda item: item[1]["total_tokens"], reverse=True)),
        "project_options": project_options,
        "by_day": {
            day: dict(sorted(source_map.items()))
            for day, source_map in sorted(by_day.items())
        },
        "recent": [record.to_dict() for record in sorted(records, key=lambda item: item.timestamp, reverse=True)[:25]],
        "record_count": len(records),
        "pricing": {
            "currency": "USD",
            "unit": "per_1m_tokens",
            "models": MODEL_PRICES_USD_PER_MTOKEN,
            "note": "Estimated from local model aliases; unknown models are priced as 0.",
        },
    }


def collect_token_usage(
    days: int | None = 30,
    project: str | None = None,
    codex_db: Path = DEFAULT_CODEX_LOG_DB,
    claude_projects: Path = DEFAULT_CLAUDE_PROJECTS,
) -> dict[str, Any]:
    codex_records = collect_codex_usage(codex_db, days=days, project_filter=project)
    claude_records = collect_claude_usage(claude_projects, days=days, project_filter=project)
    summary = summarize_usage(codex_records + claude_records, days=days)
    summary["project_filter"] = project
    summary["sources"] = {
        "codex": {"path": str(codex_db), "records": len(codex_records), "available": codex_db.exists()},
        "claude": {"path": str(claude_projects), "records": len(claude_records), "available": claude_projects.exists()},
    }
    return summary


def _empty_bucket() -> dict[str, int]:
    return {
        "requests": 0,
        "input_tokens": 0,
        "cached_tokens": 0,
        "output_tokens": 0,
        "reasoning_tokens": 0,
        "total_tokens": 0,
        "estimated_cost_usd": 0,
        "cache_efficiency": 0,
    }


def _add_record(bucket: dict[str, int], record: TokenRecord) -> None:
    bucket["requests"] += 1
    bucket["input_tokens"] += record.input_tokens
    bucket["cached_tokens"] += record.cached_tokens
    bucket["output_tokens"] += record.output_tokens
    bucket["reasoning_tokens"] += record.reasoning_tokens
    bucket["total_tokens"] += record.total_tokens
    bucket["estimated_cost_usd"] = round(bucket["estimated_cost_usd"] + estimate_cost_usd(record), 6)
    base = bucket["input_tokens"] + bucket["cached_tokens"]
    bucket["cache_efficiency"] = round(bucket["cached_tokens"] / base, 4) if base else 0


def estimate_cost_usd(record: TokenRecord) -> float:
    prices = MODEL_PRICES_USD_PER_MTOKEN.get(record.model.lower())
    if prices is None:
        prices = MODEL_PRICES_USD_PER_MTOKEN.get(record.model)
    if prices is None:
        return 0.0
    uncached_input = max(record.input_tokens - record.cached_tokens, 0)
    cost = (
        uncached_input * prices.get("input", 0)
        + record.cached_tokens * prices.get("cached", prices.get("input", 0))
        + record.output_tokens * prices.get("output", 0)
    ) / 1_000_000
    return round(cost, 6)


def _codex_project_from_response(response: dict[str, Any]) -> str:
    metadata = response.get("metadata")
    if isinstance(metadata, dict):
        for key in ("cwd", "project", "workspace"):
            value = metadata.get(key)
            if isinstance(value, str) and value:
                return value
    instructions = response.get("instructions")
    if isinstance(instructions, str):
        marker = "cwd=/"
        index = instructions.find(marker)
        if index >= 0:
            return "/" + instructions[index + len(marker) :].split()[0]
    return "Codex"


def _claude_project_from_entry(entry: dict[str, Any], path: Path, projects_dir: Path) -> str:
    cwd = entry.get("cwd")
    if isinstance(cwd, str) and cwd:
        return cwd
    try:
        relative = path.relative_to(projects_dir)
    except ValueError:
        return str(path.parent)
    folder = relative.parts[0] if relative.parts else path.parent.name
    if folder.startswith("-"):
        return "/" + folder.strip("-").replace("-", "/")
    return folder
