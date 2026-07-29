#!/usr/bin/env python3
"""Enrich repositories with GitHub API metadata without changing ranking."""

from __future__ import annotations

import argparse
import base64
import os
import re
import sys
import time
from pathlib import Path

import requests

from common import atomic_write_json, load_json, validate_report

API = "https://api.github.com"
README_LIMIT = 4_000


def api_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GitHubTrendingBrief/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def clean_readme(value: str) -> str:
    value = re.sub(r"```.*?```", " ", value, flags=re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"[#>*_`~\-]{2,}", " ", value)
    return " ".join(value.split())[:README_LIMIT]


def get_json(session: requests.Session, url: str, timeout: float) -> dict:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("GitHub API 返回结构异常")
    return payload


def enrich_one(
    session: requests.Session, repo: dict, timeout: float, include_readme: bool
) -> None:
    full_name = repo["full_name"]
    metadata = get_json(session, f"{API}/repos/{full_name}", timeout)
    repo["description"] = metadata.get("description") or repo.get("description")
    repo["topics"] = metadata.get("topics") or []
    repo["language"] = metadata.get("language") or repo.get("language")
    repo["homepage"] = metadata.get("homepage") or None
    repo["license"] = (metadata.get("license") or {}).get("spdx_id")
    if not include_readme:
        return
    try:
        readme = get_json(session, f"{API}/repos/{full_name}/readme", timeout)
        content = readme.get("content", "")
        if readme.get("encoding") == "base64" and content:
            decoded = base64.b64decode(content).decode("utf-8", errors="replace")
            repo["readme_excerpt"] = clean_readme(decoded)
    except (requests.RequestException, ValueError, base64.binascii.Error) as exc:
        repo["readme_error"] = str(exc)[:240]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--no-readme", action="store_true")
    parser.add_argument("--delay", type=float, default=0.05)
    args = parser.parse_args()
    output = args.output or args.json_path
    try:
        report = load_json(args.json_path)
        validate_report(report, require_features=False)
        session = requests.Session()
        session.headers.update(api_headers())
        for repo in report["repositories"]:
            try:
                enrich_one(
                    session, repo, args.timeout, include_readme=not args.no_readme
                )
                repo.pop("enrichment_error", None)
            except (requests.RequestException, ValueError) as exc:
                repo["enrichment_error"] = str(exc)[:240]
            time.sleep(max(args.delay, 0))
        atomic_write_json(output, report)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    failed = sum("enrichment_error" in item for item in report["repositories"])
    print(f"{output.resolve()}（补充失败 {failed} 个）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
