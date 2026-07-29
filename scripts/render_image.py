#!/usr/bin/env python3
"""Render canonical JSON through the bundled HTML/CSS template to PNG."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import load_json, validate_report

VIEWPORT = {"width": 1400, "height": 900}


def build_html(data: dict, template_path: Path) -> str:
    validate_report(data, require_features=True)
    template = template_path.read_text(encoding="utf-8")
    marker = "__REPORT_DATA__"
    if marker not in template:
        raise ValueError(f"HTML 模板缺少 {marker} 占位符")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return template.replace(marker, payload)


def launch_browser(playwright):
    try:
        return playwright.chromium.launch(headless=True)
    except Exception as first_error:
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
        ]
        for candidate in candidates:
            if Path(candidate).exists():
                return playwright.chromium.launch(
                    headless=True, executable_path=candidate
                )
        raise RuntimeError(
            "无法启动 Chromium。请运行 `playwright install chromium`，"
            f"原始错误：{first_error}"
        ) from first_error


def render(html_path: Path, png_path: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "缺少 Playwright，请先运行 `pip install -r requirements.txt`"
        ) from exc
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        try:
            page = browser.new_page(
                viewport=VIEWPORT, device_scale_factor=1
            )
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_function("window.__REPORT_READY__ === true")
            report = page.locator("#report")
            report.screenshot(path=str(png_path))
        finally:
            browser.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    template = args.template or root / "assets" / "report-template.html"
    html_path = args.html or args.json_path.with_suffix(".html")
    png_path = args.output or args.json_path.with_suffix(".png")
    try:
        data = load_json(args.json_path)
        html = build_html(data, template)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(html, encoding="utf-8")
        render(html_path, png_path)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(f"HTML 已保留（如已生成）：{html_path.resolve()}", file=sys.stderr)
        return 1
    print(png_path.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
