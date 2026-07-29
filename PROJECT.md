# GitHub Trending Brief 项目功能说明

## 1. 项目定位

`github-daily-brief` 是一个 ChatGPT/Codex Skill，用于按 GitHub Trending 页面原始顺序生成 Top 10 中文简报。

当前优先实现日榜，数据结构、文件命名和模板已预留：

- `daily`：日榜
- `weekly`：周榜
- `monthly`：月榜

默认时区为 `Asia/Shanghai`。

## 2. 当前功能

| 功能 | 当前实现 |
|---|---|
| Trending 抓取 | 直接请求 GitHub Trending HTML，并解析前 10 个项目 |
| 排名规则 | 严格保留页面顺序，不按 Star 或 Fork 重新排序 |
| 仓库补充 | 通过 GitHub REST API 获取 description、README、topics、主要语言等 |
| 中文介绍 | 由运行 Skill 的 ChatGPT/Codex 根据仓库元数据生成并写入 `feature_cn` |
| 数据输出 | 生成完整 JSON，作为所有其他格式的唯一数据源 |
| Markdown | 生成带仓库链接、增长、总 Star 和 Fork 的表格 |
| 图片 | 将 JSON 注入 HTML/CSS，通过 Playwright 或本机 Chrome 截图为 PNG |
| 飞书推送 | 支持 Webhook 卡片；配置 App 凭据后支持上传并发送 PNG |
| 安全处理 | 凭据仅从环境变量读取，错误日志不输出完整 Webhook 或密钥 |
| 失败处理 | 抓取失败时停止，不用旧数据或虚假数据生成榜单 |

说明：

- 抓取排行榜不模拟用户浏览器，不读取登录状态或 Cookie。
- Playwright 只用于打开本地 HTML 并截图。
- Python 脚本当前不调用 LLM API；仅在 ChatGPT/Codex 执行 Skill 时生成中文介绍。

## 3. 执行流程

```text
GitHub Trending HTML
  → 抓取并解析 Top 10
  → GitHub API 补充仓库元数据
  → ChatGPT/Codex 生成 feature_cn
  → 保存并校验 JSON
  → 生成 Markdown
  → HTML/CSS 渲染 PNG
  → 按需推送飞书
```

JSON、Markdown、HTML、PNG 和飞书卡片必须使用同一份仓库数据。

## 4. 目录结构

```text
github-daily-brief/
├── SKILL.md                     # Skill 触发条件、执行流程和质量约束
├── PROJECT.md                   # 项目功能与代码结构说明
├── README.md                    # 安装和基本运行命令
├── requirements.txt             # Python 依赖
├── .env.example                 # 环境变量示例
├── .gitignore                   # 忽略凭据、输出和日志
├── agents/
│   └── openai.yaml              # Skill 的界面展示信息
├── scripts/
│   ├── common.py                # 公共数据校验、日期和数字格式化
│   ├── fetch_trending.py        # 抓取并解析 Trending 页面
│   ├── enrich_repositories.py   # 调用 GitHub API 补充仓库信息
│   ├── generate_markdown.py     # JSON 转 Markdown
│   ├── render_image.py          # JSON 转 HTML 和 PNG
│   └── send_feishu.py           # 飞书卡片和图片推送
├── references/
│   ├── report-schema.md         # JSON 字段定义
│   └── feishu-message-format.md # 飞书消息及图片上传说明
├── assets/
│   ├── reference.png            # 排行榜视觉参考
│   └── report-template.html     # HTML/CSS 图片模板
└── output/                      # 运行生成的 JSON、MD、HTML、PNG
```

## 5. 当前函数职责

### `scripts/common.py`

- `shanghai_today()`：获取上海时区日期。
- `output_stem()`：生成 daily、weekly、monthly 对应文件名。
- `parse_count()`：将页面数字转换为整数。
- `format_full()`、`format_compact()`：格式化增长值和缩写数字。
- `feature_error()`：检查中文介绍长度和禁用开头。
- `validate_report()`：校验周期、Top 10、排名、URL、数字和中文介绍。
- `load_json()`、`atomic_write_json()`：读取和原子写入 JSON。

### `scripts/fetch_trending.py`

- `parse_page()`：解析 Trending HTML 中的仓库顺序和指标。
- `fetch()`：请求指定周期页面并构建报告数据。
- `main()`：处理命令行参数和输出文件。

### `scripts/enrich_repositories.py`

- `api_headers()`：构造匿名或 Token 鉴权的 GitHub API 请求头。
- `clean_readme()`：清理并截断 README 文本。
- `enrich_one()`：补充单个仓库的 API 元数据。
- `main()`：逐项补充，单仓库失败时继续处理。

### `scripts/generate_markdown.py`

- `escape_cell()`：转义 Markdown 表格特殊字符。
- `render()`：由 JSON 生成 Markdown 表格。

### `scripts/render_image.py`

- `build_html()`：将 JSON 注入 HTML 模板。
- `launch_browser()`：启动 Playwright Chromium 或本机 Chrome。
- `render()`：打开本地 HTML 并截图为 PNG。

### `scripts/send_feishu.py`

- `card_payload()`：生成飞书交互卡片。
- `post_webhook()`：发送卡片或图片消息。
- `tenant_token()`：用 App ID/Secret 获取 tenant token。
- `upload_image()`：上传 PNG 并返回 `image_key`。

## 6. 配置项

| 环境变量 | 必需性 | 用途 |
|---|---|---|
| `GITHUB_TOKEN` | 可选 | 提高 GitHub API 限额和稳定性 |
| `FEISHU_WEBHOOK_URL` | 推送卡片必需 | 飞书群自定义机器人地址 |
| `FEISHU_APP_ID` | 推送图片必需 | 获取 tenant token |
| `FEISHU_APP_SECRET` | 推送图片必需 | 获取 tenant token |

`.env` 不会被脚本自动加载，运行前需要执行：

```bash
set -a
source .env
set +a
```

## 7. 输出文件

Daily：

```text
output/github-trending-YYYY-MM-DD.json
output/github-trending-YYYY-MM-DD.md
output/github-trending-YYYY-MM-DD.html
output/github-trending-YYYY-MM-DD.png
```

Weekly 和 monthly 会在文件名中增加周期，避免覆盖日榜。

## 8. 当前边界

- GitHub 没有提供等价的官方 Trending 排名 API，页面结构变化后可能需要更新解析规则。
- 未配置 `GITHUB_TOKEN` 时使用匿名 GitHub API，可能受到较低的请求限额。
- 终端单独运行脚本不会自动生成中文 `feature_cn`。
