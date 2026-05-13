from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import DEFAULT_DB
from .report import build_daily_markdown
from .store import connect, init_db, list_items, row_to_dict, search_items
from .usage import collect_token_usage


class ApiHandler(BaseHTTPRequestHandler):
    db_path: Path = DEFAULT_DB

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if parsed.path == "/health":
            self._json({"ok": True})
            return
        if parsed.path == "/api/items":
            days = int(query.get("days", ["7"])[0])
            limit = int(query.get("limit", ["50"])[0])
            with connect(self.db_path) as conn:
                init_db(conn)
                rows = list_items(conn, days=days, limit=limit)
            self._json({"items": [row_to_dict(row) for row in rows]})
            return
        if parsed.path == "/api/search":
            term = query.get("q", [""])[0]
            limit = int(query.get("limit", ["20"])[0])
            with connect(self.db_path) as conn:
                init_db(conn)
                rows = search_items(conn, term, limit=limit) if term else []
            self._json({"items": [row_to_dict(row) for row in rows]})
            return
        if parsed.path == "/api/daily":
            days = int(query.get("days", ["3"])[0])
            limit = int(query.get("limit", ["300"])[0])
            per_category_limit = int(query.get("per_category_limit", ["5"])[0])
            with connect(self.db_path) as conn:
                init_db(conn)
                rows = list_items(conn, days=days, limit=limit)
            self._text(
                build_daily_markdown(rows, days, per_category_limit),
                "text/markdown; charset=utf-8",
            )
            return
        if parsed.path == "/api/token-usage":
            days_arg = int(query.get("days", ["30"])[0])
            days = days_arg if days_arg > 0 else None
            project = query.get("project", [""])[0] or None
            self._json(collect_token_usage(days=days, project=project))
            return
        if parsed.path in {"/dashboard/tokens", "/tokens"}:
            self._text(token_dashboard_html(), "text/html; charset=utf-8")
            return
        self.send_error(404, "Not found")

    def log_message(self, format: str, *args: object) -> None:
        return

    def _json(self, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _text(self, value: str, content_type: str) -> None:
        body = value.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(host: str, port: int, db_path: Path = DEFAULT_DB) -> None:
    ApiHandler.db_path = db_path
    server = ThreadingHTTPServer((host, port), ApiHandler)
    print(f"Serving xinyuan-scan on http://{host}:{port}")
    server.serve_forever()


def token_dashboard_html() -> str:
    return """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Token Usage</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #1f2933;
      --muted: #667085;
      --line: #d9e1e8;
      --panel: #f7f9fb;
      --codex: #2f7d62;
      --claude: #b85c38;
      --accent: #4f6fbd;
      --bg: #ffffff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: var(--bg);
    }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 22px 28px 14px;
      border-bottom: 1px solid var(--line);
    }
    h1 { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: 0; }
    .controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    label { color: var(--muted); font-size: 13px; }
    select, button {
      height: 34px;
      border: 1px solid var(--line);
      background: white;
      color: var(--ink);
      border-radius: 6px;
      padding: 0 10px;
      font: inherit;
    }
    button { background: var(--ink); color: white; cursor: pointer; }
    main { padding: 22px 28px 34px; display: grid; gap: 22px; }
    .metrics { display: grid; grid-template-columns: repeat(5, minmax(130px, 1fr)); gap: 10px; }
    .metric { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px; }
    .metric span { display: block; color: var(--muted); font-size: 12px; }
    .metric strong { display: block; margin-top: 6px; font-size: 22px; }
    .grid { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(300px, .8fr); gap: 18px; align-items: start; }
    section { min-width: 0; }
    h2 { font-size: 15px; margin: 0 0 10px; }
    .chart {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      min-height: 260px;
    }
    .bars { display: grid; gap: 9px; }
    .bar-row { display: grid; grid-template-columns: 92px 1fr 86px; gap: 10px; align-items: center; font-size: 13px; }
    .track { height: 22px; background: #edf2f6; border-radius: 4px; overflow: hidden; display: flex; }
    .segment.codex { background: var(--codex); }
    .segment.claude { background: var(--claude); }
    table { width: 100%; border-collapse: collapse; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
    th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); font-size: 13px; }
    th { background: var(--panel); color: var(--muted); font-weight: 600; }
    tr:last-child td { border-bottom: 0; }
    .pill { display: inline-block; min-width: 62px; padding: 3px 7px; border-radius: 999px; color: white; text-align: center; font-size: 12px; }
    .pill.codex { background: var(--codex); }
    .pill.claude { background: var(--claude); }
    .status { color: var(--muted); font-size: 12px; }
    @media (max-width: 900px) {
      header { align-items: flex-start; flex-direction: column; }
      .metrics { grid-template-columns: repeat(2, minmax(130px, 1fr)); }
      .grid { grid-template-columns: 1fr; }
      .bar-row { grid-template-columns: 72px 1fr 70px; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Codex / Claude Token Usage</h1>
    <div class="controls">
      <label for="days">Range</label>
      <select id="days">
        <option value="1">Today</option>
        <option value="7">7d</option>
        <option value="30" selected>30d</option>
        <option value="90">90d</option>
        <option value="0">All</option>
      </select>
      <label for="project">Project</label>
      <select id="project"><option value="">All projects</option></select>
      <button id="refresh" type="button">Refresh</button>
      <span class="status" id="status"></span>
    </div>
  </header>
  <main>
    <div class="metrics" id="metrics"></div>
    <div class="grid">
      <section>
        <h2>Daily Total</h2>
        <div class="chart"><div class="bars" id="daily"></div></div>
      </section>
      <section>
        <h2>Source Split</h2>
        <table id="source-table"></table>
      </section>
    </div>
    <div class="grid">
      <section>
        <h2>Models</h2>
        <table id="model-table"></table>
      </section>
      <section>
        <h2>Projects</h2>
        <table id="project-table"></table>
      </section>
    </div>
    <div class="grid">
      <section>
        <h2>Recent Requests</h2>
        <table id="recent-table"></table>
      </section>
      <section>
        <h2>Notes</h2>
        <table><tbody><tr><td>Cost is estimated from local model aliases. Unknown models are priced as 0.</td></tr><tr><td>Dashboard returns aggregate usage only; prompts and message text stay out of the API.</td></tr></tbody></table>
      </section>
    </div>
  </main>
  <script>
    const fmt = new Intl.NumberFormat("en-US");
    const metrics = document.getElementById("metrics");
    const daily = document.getElementById("daily");
    const status = document.getElementById("status");
    const days = document.getElementById("days");
    const project = document.getElementById("project");

    function n(value) { return fmt.format(value || 0); }
    function usd(value) { return "$" + Number(value || 0).toFixed(4); }
    function pct(value) { return `${Math.round((value || 0) * 100)}%`; }
    function sourceClass(source) { return source === "claude" ? "claude" : "codex"; }
    function bucketTotal(bucket) { return bucket ? bucket.total_tokens || 0 : 0; }

    function renderMetrics(data) {
      const t = data.totals || {};
      metrics.innerHTML = [
        ["Total", t.total_tokens],
        ["Est. Cost", usd(t.estimated_cost_usd)],
        ["Input", t.input_tokens],
        ["Cached", t.cached_tokens],
        ["Cache Hit", pct(t.cache_efficiency)],
        ["Output", t.output_tokens],
        ["Requests", t.requests],
      ].map(([label, value]) => `<div class="metric"><span>${label}</span><strong>${typeof value === "string" ? value : n(value)}</strong></div>`).join("");
    }

    function renderDaily(data) {
      const rows = Object.entries(data.by_day || {});
      const max = Math.max(1, ...rows.map(([, sources]) => Object.values(sources).reduce((sum, b) => sum + bucketTotal(b), 0)));
      daily.innerHTML = rows.map(([day, sources]) => {
        const codex = bucketTotal(sources.codex);
        const claude = bucketTotal(sources.claude);
        const total = codex + claude;
        const codexWidth = total ? (codex / max) * 100 : 0;
        const claudeWidth = total ? (claude / max) * 100 : 0;
        return `<div class="bar-row">
          <span>${day.slice(5)}</span>
          <div class="track"><div class="segment codex" style="width:${codexWidth}%"></div><div class="segment claude" style="width:${claudeWidth}%"></div></div>
          <strong>${n(total)}</strong>
        </div>`;
      }).join("") || "<p class='status'>No token records found.</p>";
    }

    function table(id, headers, rows) {
      document.getElementById(id).innerHTML = `<thead><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody>`;
    }

    function renderTables(data) {
      table("source-table", ["Source", "Requests", "Total", "Cache", "Cost"], Object.entries(data.by_source || {}).map(([source, b]) =>
        `<tr><td><span class="pill ${sourceClass(source)}">${source}</span></td><td>${n(b.requests)}</td><td>${n(b.total_tokens)}</td><td>${pct(b.cache_efficiency)}</td><td>${usd(b.estimated_cost_usd)}</td></tr>`
      ));
      table("model-table", ["Model", "Requests", "Total", "Cache", "Cost"], Object.entries(data.by_model || {}).map(([model, b]) =>
        `<tr><td>${model}</td><td>${n(b.requests)}</td><td>${n(b.total_tokens)}</td><td>${pct(b.cache_efficiency)}</td><td>${usd(b.estimated_cost_usd)}</td></tr>`
      ));
      table("recent-table", ["When", "Source", "Model", "Cost", "Total"], (data.recent || []).slice(0, 12).map(r =>
        `<tr><td>${new Date(r.timestamp).toLocaleString()}</td><td><span class="pill ${sourceClass(r.source)}">${r.source}</span></td><td>${r.model}</td><td>${usd(r.estimated_cost_usd)}</td><td>${n(r.total_tokens)}</td></tr>`
      ));
      table("project-table", ["Project", "Requests", "Total", "Cost"], Object.entries(data.by_project || {}).slice(0, 12).map(([name, b]) =>
        `<tr><td>${name}</td><td>${n(b.requests)}</td><td>${n(b.total_tokens)}</td><td>${usd(b.estimated_cost_usd)}</td></tr>`
      ));
    }

    function renderProjectOptions(data) {
      const current = project.value;
      if (current && project.options.length > 1) return;
      const options = [`<option value="">All projects</option>`].concat((data.project_options || []).map(name =>
        `<option value="${name.replaceAll('"', '&quot;')}">${name}</option>`
      ));
      project.innerHTML = options.join("");
      project.value = current;
    }

    async function load() {
      status.textContent = "Loading";
      const params = new URLSearchParams({ days: days.value });
      if (project.value) params.set("project", project.value);
      const response = await fetch(`/api/token-usage?${params.toString()}`);
      const data = await response.json();
      renderProjectOptions(data);
      renderMetrics(data);
      renderDaily(data);
      renderTables(data);
      status.textContent = `Updated ${new Date(data.generated_at).toLocaleTimeString()}`;
    }

    document.getElementById("refresh").addEventListener("click", load);
    days.addEventListener("change", load);
    project.addEventListener("change", load);
    load().catch(err => { status.textContent = err.message; });
  </script>
</body>
</html>"""
