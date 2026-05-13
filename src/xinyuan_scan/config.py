from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "sources.yaml"
DEFAULT_DB = ROOT / "data" / "xinyuan.db"
DEFAULT_REPORT = ROOT / "reports" / "ai-daily.md"


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    url: str
    type: str
    category: str
    weight: float = 1.0


@dataclass(frozen=True)
class AppConfig:
    sources: list[Source]
    keywords: list[str]
    half_life_hours: float


def load_config(path: Path = DEFAULT_CONFIG) -> AppConfig:
    data = path.read_text(encoding="utf-8")
    return parse_config(data)


def parse_config(text: str) -> AppConfig:
    sources: list[Source] = []
    keywords: list[str] = []
    half_life_hours = 72.0
    current: dict[str, str] | None = None
    in_sources = False
    in_keywords = False

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        if stripped == "sources:":
            in_sources = True
            in_keywords = False
            continue
        if stripped == "scoring:":
            if current:
                sources.append(_source_from_dict(current))
                current = None
            in_sources = False
            in_keywords = False
            continue
        if stripped == "keywords:":
            in_keywords = True
            continue

        if in_sources and stripped.startswith("- "):
            if current:
                sources.append(_source_from_dict(current))
            current = {}
            key, value = _split_key_value(stripped[2:])
            current[key] = value
            continue

        if in_sources and current is not None:
            key, value = _split_key_value(stripped)
            current[key] = value
            continue

        if in_keywords and stripped.startswith("- "):
            keywords.append(stripped[2:].strip())
            continue

        if stripped.startswith("half_life_hours:"):
            _, value = _split_key_value(stripped)
            half_life_hours = float(value)

    if current:
        sources.append(_source_from_dict(current))

    if not sources:
        raise ValueError("sources.yaml must contain at least one source")
    return AppConfig(sources=sources, keywords=keywords, half_life_hours=half_life_hours)


def _split_key_value(line: str) -> tuple[str, str]:
    if ":" not in line:
        raise ValueError(f"invalid config line: {line}")
    key, value = line.split(":", 1)
    return key.strip(), value.strip().strip('"').strip("'")


def _source_from_dict(data: dict[str, str]) -> Source:
    required = ["id", "name", "url", "type", "category"]
    missing = [key for key in required if not data.get(key)]
    if missing:
        raise ValueError(f"source missing fields: {', '.join(missing)}")
    return Source(
        id=data["id"],
        name=data["name"],
        url=data["url"],
        type=data["type"],
        category=data["category"],
        weight=float(data.get("weight", "1.0")),
    )

