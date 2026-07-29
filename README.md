# github-daily-brief

生成 GitHub Trending 日榜 Top 10 的结构化 JSON、Markdown 表格和适合飞书群查看的 PNG，并可选推送到飞书机器人。默认时区为 Asia/Shanghai；数据结构、文件名和模板已支持 daily、weekly、monthly。

## 安装

```bash
python -m pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

`.env` 不会自动加载；请由 shell、任务运行器或密钥管理工具注入环境变量。

## 生成日报

```bash
python scripts/fetch_trending.py --period daily --top 10
python scripts/enrich_repositories.py output/github-trending-YYYY-MM-DD.json
```

此时根据 JSON 中 description、topics、language、readme_excerpt 写入每项 `feature_cn`，然后执行：

```bash
python scripts/generate_markdown.py output/github-trending-YYYY-MM-DD.json
python scripts/render_image.py output/github-trending-YYYY-MM-DD.json
```

## 推送飞书

```bash
python scripts/send_feishu.py output/github-trending-YYYY-MM-DD.json \
  --markdown output/github-trending-YYYY-MM-DD.md \
  --image output/github-trending-YYYY-MM-DD.png
```

可先追加 `--dry-run` 预览卡片。只有用户明确要求时才发送。
