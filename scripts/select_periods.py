#!/usr/bin/env python3
"""Select report periods from the invocation type, date, and user prompt."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

PERIOD_ORDER = ("daily", "weekly", "monthly")
PROMPT_PATTERNS = {
    "daily": re.compile(
        r"日报|日榜|日简报|日的简报|日度|每日|今日|今天|当天|daily",
        re.IGNORECASE,
    ),
    "weekly": re.compile(
        r"周报|周榜|周简报|周的简报|周度|每周|本周|这周|weekly",
        re.IGNORECASE,
    ),
    "monthly": re.compile(
        r"月报|月榜|月简报|月的简报|月度|每月|本月|这个月|monthly",
        re.IGNORECASE,
    ),
}


def shanghai_date() -> date:
    return datetime.now(ZoneInfo("Asia/Shanghai")).date()


def is_month_end(target: date) -> bool:
    return (target + timedelta(days=1)).month != target.month


def scheduled_periods(target: date) -> list[str]:
    periods = ["daily"]
    if target.weekday() == 6:
        periods.append("weekly")
    if is_month_end(target):
        periods.append("monthly")
    return periods


def prompt_periods(prompt: str) -> list[str]:
    normalized = re.sub(r"[\s,，、/和与及+]+", "", prompt.casefold())
    if "日周月" in normalized or "dailyweeklymonthly" in normalized:
        return list(PERIOD_ORDER)
    selected = [
        period for period in PERIOD_ORDER if PROMPT_PATTERNS[period].search(prompt)
    ]
    return selected or ["daily"]


def select_periods(trigger: str, target: date, prompt: str = "") -> list[str]:
    if trigger == "scheduled":
        return scheduled_periods(target)
    if trigger == "user":
        return prompt_periods(prompt)
    raise ValueError(f"不支持的触发类型：{trigger}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trigger", choices=("scheduled", "user"), required=True)
    parser.add_argument("--date", help="Asia/Shanghai 日期，格式 YYYY-MM-DD")
    parser.add_argument("--prompt", default="", help="用户原始请求；仅 user 触发使用")
    args = parser.parse_args()
    try:
        target = date.fromisoformat(args.date) if args.date else shanghai_date()
        periods = select_periods(args.trigger, target, args.prompt)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(periods, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
