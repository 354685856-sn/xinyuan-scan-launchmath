# AIHOT-like 信源日报 Skill

当用户要求查看 AI 热点、AI 日报、最近 AI 新闻、某个公司或关键词的 AI 动态时，使用这个 Skill。

## 能力

- 调用当前仓库的 `xinyuan_scan` 工具读取本地 SQLite 信源库。
- 必要时先运行抓取命令更新信源。
- 输出中文摘要，优先给出标题、来源、链接、分数和为什么重要。

## 推荐流程

1. 在仓库根目录运行：

   ```bash
   python -m xinyuan_scan scan
   ```

2. 生成日报：

   ```bash
   python -m xinyuan_scan daily --days 3 --limit 20 --print
   ```

3. 搜索关键词：

   ```bash
   python -m xinyuan_scan search "OpenAI" --json
   ```

## 输出要求

- 用中文回答。
- 不要把整篇文章复制给用户。
- 明确标注来源和链接。
- 如果本地库没有结果，先建议运行 `scan` 更新。

