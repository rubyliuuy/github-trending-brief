---
name: github-daily-brief
description: Generate and deliver GitHub Trending Top 10 daily, weekly, and monthly briefs with Chinese feature summaries, Star growth, color-coded PNG images, Feishu delivery, and 300-character technical trend insights for weekly and monthly reports. Use for scheduled or automation runs and for prompts mentioning GitHub Trending, GitHub Top 10, 日报、日榜、日简报、周报、周榜、周简报、月报、月榜、月简报, trend insights, technical talking points, or Feishu GitHub briefs. On scheduled runs, always generate the daily brief, add the weekly brief and insight on Sundays, and add the monthly brief and insight on the last day of the month.
---

# GitHub 趋势简报

按 GitHub Trending 页面原始顺序生成日、周、月 Top 10 中文图文简报。始终使用 `Asia/Shanghai` 判断日期。

## 触发与周期选择

先判断调用来自定时任务还是用户请求，再运行 `scripts/select_periods.py`。脚本按 `daily`、`weekly`、`monthly` 的固定顺序返回周期，禁止自行重排。

定时任务触发时，运行：

```bash
python scripts/select_periods.py --trigger scheduled --date YYYY-MM-DD
```

- 每天都生成并推送日简报。
- 星期日额外生成并推送周简报。
- 每月最后一天额外生成并推送月简报。
- 星期日恰逢月末时生成并推送日、周、月三份简报；使用各自文件名并分别发送，禁止合并或覆盖。

用户请求触发时，把原始请求传入：

```bash
python scripts/select_periods.py --trigger user --prompt "生成周简报"
```

- 日报、日榜、日简报、每日、今日、`daily` 选择 `daily`。
- 周报、周榜、周简报、每周、本周、`weekly` 选择 `weekly`。
- 月报、月榜、月简报、每月、本月、`monthly` 选择 `monthly`。
- 同时出现多个周期时全部生成；“日、周、月简报”生成三份。
- 只提到 GitHub Trending、Top 10 或“简报”而未指定周期时，默认选择 `daily`。
- 用户请求不自动套用星期日或月末规则；只生成请求命中的周期。

## 执行流程

在本 Skill 根目录执行。对周期选择脚本返回的每个周期分别完成以下流程：

1. 运行 `scripts/fetch_trending.py --period PERIOD --top 10` 抓取当前周期并保存 JSON。抓取失败时停止该周期；不得使用旧数据或补造数据。
2. 运行 `scripts/enrich_repositories.py` 补充 description、README 摘要、topics 和主要语言。单仓库失败不影响其他仓库。
3. 阅读每个仓库的 `description`、`topics`、`language` 和 `readme_excerpt`，为 `feature_cn` 写一句 15～35 个可见字符的中文介绍：
   - 不照抄英文，不以“这是一个”“该项目”开头。
   - 只陈述元数据能够支持的功能；信息不足时保守表述。
   - AI、Agent、RAG、Database 等常用名词可保留英文。
   - 保持 JSON 中 `rank` 和项目数组顺序不变。
4. 对 `weekly` 和 `monthly` 额外生成 `trend_insight_cn`，日榜不得生成该字段：
   - 写 280～320 个可见字符，面向技术负责人，使用简洁、可复述的中文。
   - 只依据当前 JSON 的排名、周期 Star 增长、项目介绍与元数据；没有历史快照时不得声称环比上升、下降或长期趋势。
   - 引用至少两个上榜项目，提炼 2～3 个技术信号，并说明团队采用价值、工程风险或观察边界。
   - 以“话术：”结尾，给出 1～2 句可直接在技术例会、管理层沟通或同行交流中使用的表达。
   - 禁止堆砌项目摘要、空泛判断、投资建议和无法由榜单支持的结论。
5. 运行 `scripts/generate_markdown.py` 生成榜单 Markdown；周榜和月榜再运行 `scripts/generate_insight.py` 生成同名 `.insight.md` 洞察报告。
6. 运行 `scripts/render_image.py` 生成同名 HTML 和 PNG；PNG 失败时保留 HTML 并报告原因。
7. 定时任务触发时自动推送所有已生成周期；用户请求仅在明确要求推送时发送。每个周期的榜单只发送一条消息：配置 App 凭据且 PNG 可用时发送图片，否则发送交互卡片。
8. 发送周榜或月榜后，紧接着用 `scripts/send_feishu.py JSON_PATH --insight` 推送对应趋势洞察。洞察必须使用飞书普通文本消息，包含标题、日期、数据来源和正文；不得使用交互卡片、富文本卡片或图片。
9. 按“日榜 → 周榜 → 周榜洞察 → 月榜 → 月榜洞察”的顺序处理和发送。单个产物失败时记录原因并继续后续产物，不自动重试，最后逐项报告结果与文件路径。

## 常用命令

```bash
python scripts/fetch_trending.py --period daily --top 10
python scripts/enrich_repositories.py output/github-trending-YYYY-MM-DD.json
python scripts/generate_markdown.py output/github-trending-YYYY-MM-DD.json
python scripts/render_image.py output/github-trending-YYYY-MM-DD.json
python scripts/send_feishu.py output/github-trending-YYYY-MM-DD.json --dry-run
python scripts/send_feishu.py output/github-trending-YYYY-MM-DD.json
python scripts/send_feishu.py --image output/github-trending-YYYY-MM-DD.png
python scripts/generate_insight.py output/github-trending-weekly-YYYY-MM-DD.json
python scripts/send_feishu.py output/github-trending-weekly-YYYY-MM-DD.json --insight --dry-run
python scripts/send_feishu.py output/github-trending-weekly-YYYY-MM-DD.json --insight
```

周榜或月榜使用 `--period weekly` / `--period monthly`。Daily 保留 `github-trending-YYYY-MM-DD.*` 文件名；其他周期使用 `github-trending-weekly-YYYY-MM-DD.*` 或 `github-trending-monthly-YYYY-MM-DD.*`，避免互相覆盖。

## 数据与质量约束

- 抓取脚本是排名唯一来源；不得按 Star、Fork 或增长重新排序。
- JSON、Markdown、HTML、PNG 必须源自同一个 JSON 文件。
- 在生成 Markdown 和图片前，确认恰有 10 条记录、排名连续、必填数值存在、`feature_cn` 合规。
- PNG 中项目名必须完整显示；模板会按实际宽度自动缩小项目名字号，不得用省略号截断。
- 日榜使用蓝色、周榜使用紫色、月榜使用橙金色；PNG 主色和榜单飞书卡片标题色必须与周期一致。洞察使用普通文本，不应用颜色主题。
- 周榜和月榜 JSON 必须包含合规的 `trend_insight_cn`，并生成 `.insight.md`；日榜不生成洞察。
- API 令牌只从环境变量读取。不得输出完整 `GITHUB_TOKEN`、Webhook、App ID 或 App Secret。
- 推送格式和上传流程见 `references/feishu-message-format.md`；字段定义见 `references/report-schema.md`。
- 视觉模板位于 `assets/report-template.html`，参考图位于 `assets/reference.png`。

## 失败处理

- Trending 页面不可访问、结构无法解析或 Top 10 不完整：不生成新榜单，明确报告 HTTP 状态、超时或解析错误。
- 单仓库补充失败：保留抓取字段，在该仓库 `enrichment_error` 中记录脱敏错误并继续。
- 中文介绍不合规：停止 Markdown/图片生成，列出具体排名和原因。
- 周榜或月榜洞察不合规：保留已生成榜单，不生成或推送洞察，列出长度、项目引用或“话术：”缺失等具体原因。
- 飞书失败：保留本地文件，报告脱敏后的 HTTP 状态与错误信息，不自动重复发送。
