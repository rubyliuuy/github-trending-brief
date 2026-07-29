#!/usr/bin/env python3
"""Fetch GitHub Trending in page order and write a validated JSON report."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from common import PERIODS, atomic_write_json, output_stem, parse_count, shanghai_today

BASE_URL = "https://github.com/trending"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 GitHubTrendingBrief/1.0"
)


def text_of(node) -> str:
    return " ".join(node.get_text(" ", strip=True).split()) if node else ""


def parse_page(html: str, top: int) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    articles = soup.select("article.Box-row")
    if len(articles) < top:
        message = soup.select_one("main h1, main h2, .blankslate")
        detail = text_of(message)[:160]
        raise ValueError(
            f"页面只解析到 {len(articles)} 个仓库，少于所需 {top}"
            + (f"；页面提示：{detail}" if detail else "")
        )

    repositories: list[dict] = []
    for rank, article in enumerate(articles[:top], start=1):
        link = article.select_one("h2 a")
        href = link.get("href", "").strip() if link else ""
        parts = [part for part in href.split("/") if part]
        if len(parts) != 2:
            raise ValueError(f"第 {rank} 名仓库链接无法解析：{href!r}")
        full_name = "/".join(parts)
        star_node = article.select_one(f'a[href="/{full_name}/stargazers"]')
        fork_node = article.select_one(f'a[href="/{full_name}/forks"]')
        growth_node = article.select_one("span.d-inline-block.float-sm-right")
        description_node = article.select_one("p")
        language_node = article.select_one(
            '[itemprop="programmingLanguage"]'
        )
        growth_text = text_of(growth_node)
        if not growth_text:
            raise ValueError(f"第 {rank} 名缺少周期 Star 增长：{full_name}")
        repositories.append(
            {
                "rank": rank,
                "full_name": full_name,
                "owner": parts[0],
                "repository": parts[1],
                "description": text_of(description_node) or None,
                "feature_cn": "",
                "period_stars": parse_count(growth_text, "period_stars"),
                "total_stars": parse_count(text_of(star_node), "total_stars"),
                "forks": parse_count(text_of(fork_node), "forks"),
                "language": text_of(language_node) or None,
                "topics": [],
                "readme_excerpt": None,
                "url": f"https://github.com/{full_name}",
            }
        )
    return repositories


def fetch(period: str, top: int, timeout: float) -> dict:
    url = f"{BASE_URL}?since={period}"
    try:
        response = requests.get(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
            },
            timeout=timeout,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"GitHub Trending 抓取失败：{exc}") from exc
    repositories = parse_page(response.text, top)
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    return {
        "schema_version": "1.0",
        "period": period,
        "period_label_zh": PERIODS[period]["zh"],
        "date": now.date().isoformat(),
        "timezone": "Asia/Shanghai",
        "generated_at": now.isoformat(timespec="seconds"),
        "source": PERIODS[period]["source"],
        "source_url": url,
        "ranking_rule": "GitHub Trending page order",
        "repositories": repositories,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--period", choices=PERIODS, default="daily")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--date", default=shanghai_today())
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.top != 10:
        parser.error("当前版本仅支持 --top 10")
    output = args.output or (
        Path(__file__).resolve().parents[1]
        / "output"
        / f"{output_stem(args.period, args.date)}.json"
    )
    try:
        report = fetch(args.period, args.top, args.timeout)
        report["date"] = args.date
        atomic_write_json(output, report)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
