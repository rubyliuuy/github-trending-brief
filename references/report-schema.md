# 报告数据结构

JSON 是 Markdown、HTML、PNG 和飞书消息的唯一数据源。

## 顶层字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema_version` | string | 当前为 `1.0` |
| `period` | enum | `daily`、`weekly`、`monthly` |
| `period_label_zh` | string | 日榜、周榜、月榜 |
| `date` | string | Asia/Shanghai 日期，`YYYY-MM-DD` |
| `timezone` | string | 固定为 `Asia/Shanghai` |
| `generated_at` | string | ISO 8601 时间 |
| `source` | string | GitHub Trending 周期标签 |
| `source_url` | string | 实际抓取 URL |
| `ranking_rule` | string | 固定说明页面顺序 |
| `repositories` | array | 恰好 10 条，顺序不可改变 |
| `trend_insight_cn` | string | 周榜/月榜必需，280～320 个可见字符的技术趋势洞察；日榜不使用 |

## repositories 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `rank` | integer | 1～10，按页面顺序连续 |
| `full_name` | string | `owner/repository` |
| `owner` | string | 仓库所有者 |
| `repository` | string | 仓库名 |
| `description` | string/null | 页面或 API 描述 |
| `feature_cn` | string | 15～35 个可见字符的中文特性 |
| `period_stars` | integer | 当前周期新增 Star |
| `total_stars` | integer | 总 Star |
| `forks` | integer | Fork 数 |
| `language` | string/null | 主要语言 |
| `topics` | array | GitHub topics |
| `readme_excerpt` | string/null | README 清理后的前 4,000 字符 |
| `url` | string | GitHub 仓库地址 |

Daily 输出名为 `github-trending-YYYY-MM-DD.*`。Weekly 与 monthly 分别增加 `-weekly`、`-monthly`，从而为多周期并存预留空间。

周榜与月榜额外生成 `github-trending-weekly-YYYY-MM-DD.insight.md` 或 `github-trending-monthly-YYYY-MM-DD.insight.md`。洞察必须引用至少两个上榜项目并包含“话术：”。
