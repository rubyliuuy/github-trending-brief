---
name: github-daily-brief
description: Generate a GitHub Trending Daily Top 10 brief containing repository rankings, Chinese feature summaries, daily Star growth, total Stars, Forks, Markdown reports, PNG ranking images, and optional Feishu delivery. Use when the user requests a GitHub daily ranking, GitHub Trending report, GitHub Top 10 brief, trending repository image, or Feishu GitHub report.
---

# GitHub 日榜简报

按 GitHub Trending 页面原始顺序生成 Top 10 中文图文简报。默认周期为 `daily`，时区为 `Asia/Shanghai`；数据结构和模板同时支持 `weekly`、`monthly`。

## 执行流程

在本 Skill 根目录执行。除非用户明确指定，使用当天日期、`daily` 和 Top 10。

1. 获取当前日期（`Asia/Shanghai`）。
2. 运行 `scripts/fetch_trending.py` 抓取 Trending 页面并保存 JSON。抓取失败立即停止；不得使用旧数据或补造数据。
3. 运行 `scripts/enrich_repositories.py` 补充 description、README 摘要、topics 和主要语言。单仓库失败不影响其他仓库。
4. 阅读每个仓库的 `description`、`topics`、`language` 和 `readme_excerpt`，为 `feature_cn` 写一句 15～35 个可见字符的中文介绍：
   - 不照抄英文，不以“这是一个”“该项目”开头。
   - 只陈述元数据能够支持的功能；信息不足时保守表述。
   - AI、Agent、RAG、Database 等常用名词可保留英文。
   - 保持 JSON 中 `rank` 和项目数组顺序不变。
5. 运行 `scripts/generate_markdown.py` 生成 Markdown。
6. 运行 `scripts/render_image.py` 生成同名 HTML 和 PNG；PNG 失败时保留 HTML 并报告原因。
7. 仅当用户要求推送时，运行 `scripts/send_feishu.py`。先预览或确认目标配置存在，再发送卡片；有 App 凭据时可上传并发送 PNG。
8. 返回 JSON、Markdown、PNG 路径；若已推送，同时返回成功/失败结果。

## 常用命令

```bash
python scripts/fetch_trending.py --period daily --top 10
python scripts/enrich_repositories.py output/github-trending-YYYY-MM-DD.json
python scripts/generate_markdown.py output/github-trending-YYYY-MM-DD.json
python scripts/render_image.py output/github-trending-YYYY-MM-DD.json
python scripts/send_feishu.py output/github-trending-YYYY-MM-DD.json --markdown output/github-trending-YYYY-MM-DD.md --image output/github-trending-YYYY-MM-DD.png
```

周榜或月榜使用 `--period weekly` / `--period monthly`。Daily 保留 `github-trending-YYYY-MM-DD.*` 文件名；其他周期使用 `github-trending-weekly-YYYY-MM-DD.*` 或 `github-trending-monthly-YYYY-MM-DD.*`，避免互相覆盖。

## 数据与质量约束

- 抓取脚本是排名唯一来源；不得按 Star、Fork 或增长重新排序。
- JSON、Markdown、HTML、PNG 必须源自同一个 JSON 文件。
- 在生成 Markdown 和图片前，确认恰有 10 条记录、排名连续、必填数值存在、`feature_cn` 合规。
- API 令牌只从环境变量读取。不得输出完整 `GITHUB_TOKEN`、Webhook、App ID 或 App Secret。
- 推送格式和上传流程见 `references/feishu-message-format.md`；字段定义见 `references/report-schema.md`。
- 视觉模板位于 `assets/report-template.html`，参考图位于 `assets/reference.png`。

## 失败处理

- Trending 页面不可访问、结构无法解析或 Top 10 不完整：不生成新榜单，明确报告 HTTP 状态、超时或解析错误。
- 单仓库补充失败：保留抓取字段，在该仓库 `enrichment_error` 中记录脱敏错误并继续。
- 中文介绍不合规：停止 Markdown/图片生成，列出具体排名和原因。
- 飞书失败：保留本地文件，报告脱敏后的 HTTP 状态与错误信息，不自动重复发送。
