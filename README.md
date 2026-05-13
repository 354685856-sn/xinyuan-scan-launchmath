# AI Source Scan + LaunchMath

This repository contains two small, local-first experiments:

- `xinyuan_scan`: a lightweight AI source scanning and Agent Skill workflow.
- `LaunchMath`: an offline SwiftUI iOS app that helps indie developers calculate whether a paid App Store launch can recover fixed costs such as the USD 99 Apple Developer Program fee.

The shared philosophy is simple: keep the first version small, inspectable, locally runnable, and useful before adding heavier infrastructure.

## LaunchMath

`apps/LaunchMath` is a paid-download iOS app experiment. It is not a subscription app, ad app, analytics app, or backend app.

LaunchMath answers one narrow question:

> How many paid downloads does this App Store launch need before it clears the account cost and reaches a repeatable profit loop?

Current default assumptions:

- App price: USD 4.99
- Apple commission: 30%
- Refund rate: 3%
- Fixed account cost: USD 99
- Net per download: about USD 3.39
- Downloads to recover USD 99: about 30
- Downloads to reach a 3x account loop: about 88

What is included:

- Native SwiftUI app.
- Local-only calculation model.
- Price ladder from USD 0.99 to USD 99.99.
- Break-even and 1x / 2x / 3x account loop milestones.
- Shareable launch memo.
- Privacy manifest declaring no tracking and no collected data.
- App Store metadata, pricing strategy, review notes, privacy answers, and archive checklist.
- Browser preview at `apps/LaunchMath/Preview/index.html` for viewing the concept before paying for an Apple Developer account.

Build:

```bash
apps/LaunchMath/scripts/verify.sh
```

The script runs a simulator build, test build, unsigned generic iOS archive, and checks the archive bundle id plus export-compliance flag.

LaunchMath does not require the USD 99 Apple Developer Program fee to inspect locally. That fee is only needed for signing, TestFlight, App Store upload, and paid distribution.

## AI Source Scan Agent

这是一个轻量版 AI 信源扫描系统，目标是做出接近 AIHOT Skill 体验的自有实现：

- 从 `sources.yaml` 管理信源。
- 抓取 RSS / Atom / arXiv 官方 API / 简单网页标题。
- 用 SQLite 存储条目。
- 做 URL 与标题指纹去重。
- 按关键词、来源权重、时间新鲜度评分。
- 生成 AI 日报 Markdown。
- 提供本地 JSON API。
- 提供 Agent Skill 入口，方便 Codex、Claude Code、OpenClaw 类工具调用。
- 提供 Codex / Claude token 使用仪表盘。

## 快速开始

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m xinyuan_scan init-db
python -m xinyuan_scan scan
python -m xinyuan_scan daily --days 3 --per-category-limit 5
python -m xinyuan_scan serve --host 127.0.0.1 --port 8765
```

打开 API：

- `http://127.0.0.1:8765/api/items`
- `http://127.0.0.1:8765/api/daily?days=3&per_category_limit=5`
- `http://127.0.0.1:8765/api/token-usage?days=30`
- `http://127.0.0.1:8765/dashboard/tokens`
- `http://127.0.0.1:8765/health`

## 项目结构

```text
apps/LaunchMath/             # SwiftUI paid app break-even calculator
sources.yaml                 # 信源配置
src/xinyuan_scan/            # 核心代码
skills/aihot-like/           # Agent Skill 入口
data/                        # 本地 SQLite 数据库
reports/                     # 生成的日报
tests/                       # 标准库 unittest 测试
```

## 测试

```bash
# 开发模式（未安装包时）
PYTHONPATH=src python -m unittest -v

# 或安装后可发现测试
python -m pip install -e .
python -m unittest -v
```

## 常用命令

```bash
python -m xinyuan_scan scan --source huggingface
python -m xinyuan_scan search "Claude Code"
python -m xinyuan_scan daily --days 7 --per-category-limit 5 --output reports/ai-daily.md
python -m xinyuan_scan sources
python -m xinyuan_scan usage --days 7
```

arXiv 源默认使用 `export.arxiv.org/api/query`，比 `rss.arxiv.org` 更稳定，适合作为论文信源。

## Token 仪表盘

本地服务提供 Codex / Claude token 聚合页面：

```bash
PYTHONPATH=src python3 -m xinyuan_scan serve --host 127.0.0.1 --port 8765
```

打开：

- `http://127.0.0.1:8765/dashboard/tokens`

数据来源：

- Codex：`~/.codex/logs_2.sqlite` 中的 `response.completed` SSE usage。
- Claude：`~/.claude/projects/**/*.jsonl` 中 assistant message 的 `usage` 字段。

接口只返回聚合 token 数字、模型、日期和来源，不返回对话正文、提示词或密钥。

当前仪表盘能力：

- 时间范围：Today、7d、30d、90d、All。
- 成本估算：按内置模型别名价格表估算 USD，未知模型按 0 处理。
- 缓存效率：展示整体、来源和模型维度的 cached token 占比。
- 项目筛选：按 Claude `cwd` / Codex 可识别项目字段筛选。

## 设计边界

这个项目没有复制任何未开源后端。它实现的是同类能力：信源配置、抓取、去重、评分、日报和 Agent Skill 接口。

LaunchMath is also intentionally small and local-first. It is a product experiment around paid-download economics, not a claim that paid apps are automatically profitable.

## Codex Desktop DeepSeek Code Worker MCP

本仓库还包含一个零运行依赖的 Node.js MCP server，用于让 Codex Desktop 主线程把代码执行任务交给 Claude Code worker，并通过 `claude-deepseek` 这类 DeepSeek V4 后端包装命令运行，从而减少主线程 token 消耗。

### 工具

- `deepseek_start_implementation`：启动异步 worker，立即返回 `job_id`。
- `deepseek_get_job`：读取 job 状态、`changed_files`、`checks`、`diff`。
- `deepseek_tail_job`：读取最近 stdout/stderr tail。
- `deepseek_wait_for_job`：前台等待一小段时间；超时只返回当前状态，不杀长思考 worker。
- `deepseek_cancel_job`：显式取消 worker。
- `deepseek_doctor`：检查 Node、Git、Claude Code、`claude-deepseek` 是否可用。

### 本地检查

```bash
npm run doctor
npm run smoke
```

如果你的 DeepSeek wrapper 不叫 `claude-deepseek`：

```bash
CLAUDE_DEEPSEEK_BIN=/path/to/claude-deepseek npm run doctor
```

### Codex Desktop 配置

可用 `codex mcp add`，也可以手动写入 `~/.codex/config.toml`：

```toml
[mcp_servers.deepseek_code_worker]
command = "node"
args = ["/absolute/path/to/this/repo/src/deepseek_code_worker/server.js"]
env = { CLAUDE_DEEPSEEK_BIN = "claude-deepseek" }
```

### 权限边界

默认 `permission_mode` 是 `default`，不会默认使用 `bypassPermissions`。需要限制写入范围时使用：

```json
{
  "cwd": "/path/to/repo",
  "task": "Implement the requested change.",
  "worker_profile": "scoped_patch",
  "allowed_dirs": ["src/specific_module", "tests/specific_module"],
  "checks": ["npm test"]
}
```

`scoped_patch` 模式要求显式传入 `allowed_dirs`，并且目录必须位于 `cwd` 内。

### Claude Code 调用方式

server 以非交互模式调用：

```bash
claude-deepseek -p "<worker prompt>" --output-format stream-json --verbose --include-partial-messages --permission-mode default
```

`stream-json` 只用于 worker 输出采集；MCP 返回给 Codex 的结果会整理为 JSON 文本，包含 `server_version`、job status、changed files、checks 和 diff。
