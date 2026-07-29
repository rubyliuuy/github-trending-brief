#!/usr/bin/env python3
"""Send the report to Feishu without logging credentials."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests

from common import PERIODS, format_compact, format_full, load_json, validate_report

OPEN_API = "https://open.feishu.cn/open-apis"


class FeishuError(RuntimeError):
    pass


def response_payload(response: requests.Response, action: str) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise FeishuError(
            f"{action}失败：HTTP {response.status_code}，响应不是 JSON"
        ) from exc
    if not response.ok:
        message = str(payload.get("msg") or payload.get("message") or "")[:200]
        raise FeishuError(
            f"{action}失败：HTTP {response.status_code}"
            + (f"，{message}" if message else "")
        )
    return payload


def post_webhook(
    webhook: str, payload: dict[str, Any], timeout: float
) -> None:
    try:
        response = requests.post(webhook, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        # Never stringify the exception: requests may include the secret webhook URL.
        raise FeishuError(
            f"Webhook 请求失败：{exc.__class__.__name__}"
        ) from exc
    data = response_payload(response, "Webhook 推送")
    code = data.get("code", data.get("StatusCode", 0))
    if code not in (0, None):
        raise FeishuError(f"Webhook 推送失败：code={code}，{str(data.get('msg', ''))[:200]}")


def card_payload(data: dict) -> dict:
    config = PERIODS[data["period"]]
    rows = []
    for repo in data["repositories"]:
        rows.append(
            f'**{repo["rank"]}. [{repo["full_name"]}]({repo["url"]})**  '
            f'`{format_full(repo["period_stars"], signed=True)}` · '
            f'⭐ {format_compact(repo["total_stars"])} · '
            f'⑂ {format_compact(repo["forks"])}\n{repo["feature_cn"]}'
        )
    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "template": "blue",
                "title": {
                    "tag": "plain_text",
                    "content": f'GitHub {config["zh"]}简报 Top 10',
                },
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": f'**日期：** {data["date"]}\n'
                    f'**数据来源：** {config["source"]}\n\n' + "\n\n".join(rows),
                },
                {
                    "tag": "note",
                    "elements": [
                        {
                            "tag": "plain_text",
                            "content": "排名顺序以 GitHub Trending 页面为准",
                        }
                    ],
                },
            ],
        },
    }


def tenant_token(app_id: str, app_secret: str, timeout: float) -> str:
    response = requests.post(
        f"{OPEN_API}/auth/v3/tenant_access_token/internal",
        json={"app_id": app_id, "app_secret": app_secret},
        timeout=timeout,
    )
    payload = response_payload(response, "获取 tenant_access_token")
    if payload.get("code") != 0 or not payload.get("tenant_access_token"):
        raise FeishuError(
            f"获取 tenant_access_token 失败：code={payload.get('code')}"
        )
    return str(payload["tenant_access_token"])


def upload_image(image_path: Path, token: str, timeout: float) -> str:
    with image_path.open("rb") as handle:
        response = requests.post(
            f"{OPEN_API}/im/v1/images",
            headers={"Authorization": f"Bearer {token}"},
            data={"image_type": "message"},
            files={"image": (image_path.name, handle, "image/png")},
            timeout=timeout,
        )
    payload = response_payload(response, "上传图片")
    image_key = (payload.get("data") or {}).get("image_key")
    if payload.get("code") != 0 or not image_key:
        raise FeishuError(f"上传图片失败：code={payload.get('code')}")
    return str(image_key)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("json_path", type=Path)
    parser.add_argument("--markdown", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        data = load_json(args.json_path)
        validate_report(data, require_features=True)
        payload = card_payload(data)
        if args.dry_run:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        webhook = os.environ.get("FEISHU_WEBHOOK_URL", "").strip()
        if not webhook:
            raise FeishuError("缺少环境变量 FEISHU_WEBHOOK_URL")
        post_webhook(webhook, payload, args.timeout)
        image_sent = False
        if args.image:
            if not args.image.is_file():
                raise FeishuError(f"图片不存在：{args.image}")
            app_id = os.environ.get("FEISHU_APP_ID", "").strip()
            app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
            if not app_id or not app_secret:
                raise FeishuError(
                    "卡片已发送，但图片未发送：缺少 FEISHU_APP_ID 或 FEISHU_APP_SECRET"
                )
            token = tenant_token(app_id, app_secret, args.timeout)
            image_key = upload_image(args.image, token, args.timeout)
            post_webhook(
                webhook,
                {"msg_type": "image", "content": {"image_key": image_key}},
                args.timeout,
            )
            image_sent = True
    except (FeishuError, requests.RequestException, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print("飞书卡片发送成功" + ("，图片发送成功" if image_sent else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
