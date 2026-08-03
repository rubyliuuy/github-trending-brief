#!/usr/bin/env python3
"""Generate a weekly or monthly trend-insight Markdown report from JSON."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import PERIODS, load_json, validate_report


def render(data: dict) -> str:
    validate_report(data, require_features=True, require_insight=True)
    config = PERIODS[data["period"]]
    return "\n".join(
        [
            f'# GitHub {config["zh"]}趋势洞察',
            "",
            f'日期：{data["date"]}  ',
            f'数据来源：{config["source"]}',
            "",
            data["trend_insight_cn"].strip(),
            "",
            "> 基于本期 GitHub Trending Top 10，仅用于技术趋势研判与团队交流。",
            "",
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.json_path.with_suffix(".insight.md")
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
