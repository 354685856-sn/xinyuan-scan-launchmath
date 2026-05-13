from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import DEFAULT_CONFIG, DEFAULT_DB, DEFAULT_REPORT, load_config
from .fetch import fetch_source
from .report import build_daily_markdown
from .server import serve
from .store import connect, init_db, list_items, row_to_dict, search_items, upsert_items
from .usage import collect_token_usage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="xinyuan-scan")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db")
    sub.add_parser("sources")

    scan = sub.add_parser("scan")
    scan.add_argument("--source")

    daily = sub.add_parser("daily")
    daily.add_argument("--days", type=int, default=3)
    daily.add_argument("--limit", type=int, default=300, help="candidate pool size before sectioning")
    daily.add_argument("--per-category-limit", type=int, default=5)
    daily.add_argument("--output", type=Path, default=DEFAULT_REPORT)
    daily.add_argument("--print", action="store_true")

    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=20)
    search.add_argument("--json", action="store_true")

    server = sub.add_parser("serve")
    server.add_argument("--host", default="127.0.0.1")
    server.add_argument("--port", type=int, default=8765)

    usage = sub.add_parser("usage")
    usage.add_argument("--days", type=int, default=30)
    usage.add_argument("--project")
    usage.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "init-db":
        with connect(args.db) as conn:
            init_db(conn)
        print(f"initialized database: {args.db}")
        return 0

    config = load_config(args.config)

    if args.command == "sources":
        for source in config.sources:
            print(f"{source.id}\t{source.category}\t{source.name}\t{source.url}")
        return 0

    if args.command == "scan":
        selected = [s for s in config.sources if not args.source or s.id == args.source]
        if not selected:
            raise SystemExit(f"unknown source: {args.source}")
        total_inserted = 0
        total_skipped = 0
        with connect(args.db) as conn:
            init_db(conn)
            for source in selected:
                try:
                    items = fetch_source(source, config)
                except Exception as exc:
                    print(f"failed {source.id}: {exc}")
                    continue
                inserted, skipped = upsert_items(conn, items)
                total_inserted += inserted
                total_skipped += skipped
                print(f"{source.id}: fetched={len(items)} inserted={inserted} duplicate={skipped}")
        print(f"done: inserted={total_inserted} duplicate={total_skipped}")
        return 0

    if args.command == "daily":
        with connect(args.db) as conn:
            init_db(conn)
            rows = list_items(conn, days=args.days, limit=args.limit)
        markdown = build_daily_markdown(rows, args.days, args.per_category_limit)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown, encoding="utf-8")
        if args.print:
            print(markdown)
        else:
            print(f"wrote report: {args.output}")
        return 0

    if args.command == "search":
        with connect(args.db) as conn:
            init_db(conn)
            rows = search_items(conn, args.query, args.limit)
        payload = [row_to_dict(row) for row in rows]
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            for row in payload:
                print(f"- {row['title']} ({row['source_name']})")
                print(f"  {row['url']}")
        return 0

    if args.command == "serve":
        serve(args.host, args.port, args.db)
        return 0

    if args.command == "usage":
        payload = collect_token_usage(days=args.days if args.days > 0 else None, project=args.project)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            totals = payload["totals"]
            print(f"range_days={payload['days'] or 'all'}")
            if payload.get("project_filter"):
                print(f"project={payload['project_filter']}")
            print(f"requests={totals['requests']}")
            print(f"total_tokens={totals['total_tokens']}")
            print(f"estimated_cost_usd={totals['estimated_cost_usd']:.4f}")
            print(f"cache_efficiency={totals['cache_efficiency']:.1%}")
            print(f"input_tokens={totals['input_tokens']}")
            print(f"cached_tokens={totals['cached_tokens']}")
            print(f"output_tokens={totals['output_tokens']}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
