#!/usr/bin/env python3
"""Generate a Markdown report from the canonical JSON data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import PERIODS, format_compact, format_full, load_json, validate_report


def escape_cell(value: object) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def render(data: dict) -> str:
    validate_report(data, require_features=True)
    config = PERIODS[data["period"]]
    lines = [
        f'# GitHub {config["zh"]}简报 Top 10',
        "",
        f'日期：{data["date"]}  ',
        f'数据来源：{config["source"]}',
        "",
        f'| 排名 | 项目 | 一句话特性 | {config["growth"]} | 总 Star | Fork | 地址 |',
        "|---|---|---|---:|---:|---:|---|",
    ]
    for repo in data["repositories"]:
        name = escape_cell(repo["full_name"])
        url = repo["url"]
        feature = escape_cell(repo["feature_cn"])
        lines.append(
            "| {rank} | [{name}]({url}) | {feature} | {growth} | {stars} | "
            "{forks} | [GitHub]({url}) |".format(
                rank=repo["rank"],
                name=name,
                url=url,
                feature=feature,
                growth=format_full(repo["period_stars"], signed=True),
                stars=format_compact(repo["total_stars"]),
                forks=format_compact(repo["forks"]),
            )
        )
    lines.extend(
        [
            "",
            "> 排名顺序以 GitHub Trending 页面为准；Star 增长为社区热度参考。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.json_path.with_suffix(".md")
    try:
        data = load_json(args.json_path)
        markdown = render(data)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
