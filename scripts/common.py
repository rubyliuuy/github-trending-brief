#!/usr/bin/env python3
"""Shared validation and formatting helpers for the GitHub Trending brief."""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

PERIODS = {
    "daily": {
        "zh": "日榜",
        "source": "GitHub Trending Daily",
        "growth": "今日增长",
        "card_template": "blue",
    },
    "weekly": {
        "zh": "周榜",
        "source": "GitHub Trending Weekly",
        "growth": "本周增长",
        "card_template": "purple",
    },
    "monthly": {
        "zh": "月榜",
        "source": "GitHub Trending Monthly",
        "growth": "本月增长",
        "card_template": "orange",
    },
}


def shanghai_today() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()


def output_stem(period: str, report_date: str) -> str:
    if period not in PERIODS:
        raise ValueError(f"unsupported period: {period}")
    suffix = "" if period == "daily" else f"-{period}"
    return f"github-trending{suffix}-{report_date}"


def parse_count(value: str | int | None, field: str) -> int:
    if isinstance(value, int):
        return value
    if value is None:
        raise ValueError(f"missing {field}")
    cleaned = re.sub(r"[^\d]", "", value)
    if not cleaned:
        raise ValueError(f"invalid {field}: {value!r}")
    return int(cleaned)


def format_full(value: int, signed: bool = False) -> str:
    prefix = "+" if signed else ""
    return f"{prefix}{value:,}"


def format_compact(value: int) -> str:
    if value < 1_000:
        return f"{value:,}"
    if value < 1_000_000:
        number = value / 1_000
        return f"{number:.1f}".rstrip("0").rstrip(".") + "k"
    number = value / 1_000_000
    return f"{number:.1f}".rstrip("0").rstrip(".") + "m"


def visible_length(value: str) -> int:
    return len(re.sub(r"\s+", "", value))


def feature_error(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return "缺少 feature_cn"
    text = value.strip()
    length = visible_length(text)
    if length < 15 or length > 35:
        return f"feature_cn 可见字符数为 {length}，应为 15～35"
    if text.startswith(("这是一个", "该项目")):
        return "feature_cn 使用了空泛开头"
    if "\n" in text or "|" in text:
        return "feature_cn 不得包含换行或竖线"
    return None


def insight_error(data: dict[str, Any]) -> str | None:
    if data.get("period") not in ("weekly", "monthly"):
        return "趋势洞察仅适用于 weekly 或 monthly"
    value = data.get("trend_insight_cn")
    if not isinstance(value, str) or not value.strip():
        return "缺少 trend_insight_cn"
    text = value.strip()
    length = visible_length(text)
    if length < 280 or length > 320:
        return f"trend_insight_cn 可见字符数为 {length}，应为 280～320"
    if "话术：" not in text:
        return "trend_insight_cn 必须包含“话术：”"
    lowered = text.casefold()
    mentions = 0
    for repo in data.get("repositories", []):
        names = (repo.get("full_name"), repo.get("repository"))
        if any(
            isinstance(name, str) and name.casefold() in lowered
            for name in names
        ):
            mentions += 1
    if mentions < 2:
        return "trend_insight_cn 必须引用至少两个上榜项目"
    return None


def validate_report(
    data: dict[str, Any],
    require_features: bool = True,
    require_insight: bool = False,
) -> None:
    period = data.get("period")
    if period not in PERIODS:
        raise ValueError("period 必须为 daily、weekly 或 monthly")
    repos = data.get("repositories")
    if not isinstance(repos, list) or len(repos) != 10:
        raise ValueError(f"repositories 必须恰好包含 10 条，当前为 {len(repos or [])}")
    errors: list[str] = []
    for index, repo in enumerate(repos, start=1):
        if repo.get("rank") != index:
            errors.append(f"第 {index} 条 rank 应为 {index}")
        full_name = repo.get("full_name")
        if not isinstance(full_name, str) or full_name.count("/") != 1:
            errors.append(f"第 {index} 条 full_name 无效")
        url = repo.get("url")
        if not isinstance(url, str) or not url.startswith("https://github.com/"):
            errors.append(f"第 {index} 条 url 无效")
        for field in ("period_stars", "total_stars", "forks"):
            if not isinstance(repo.get(field), int) or repo[field] < 0:
                errors.append(f"第 {index} 条 {field} 无效")
        if require_features:
            issue = feature_error(repo.get("feature_cn"))
            if issue:
                errors.append(f"第 {index} 条：{issue}")
    if require_insight:
        issue = insight_error(data)
        if issue:
            errors.append(issue)
    if errors:
        raise ValueError("；".join(errors))


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("JSON 根节点必须是对象")
    return data


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
