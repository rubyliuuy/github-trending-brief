# 飞书消息与图片上传

`send_feishu.py` 默认向 `FEISHU_WEBHOOK_URL` 发送宽屏交互卡片，卡片包含标题、日期、Top 10 项目链接、中文特性和三项指标。

## 环境变量

- `FEISHU_WEBHOOK_URL`：自定义机器人 Webhook，发送卡片必需。
- `FEISHU_APP_ID`、`FEISHU_APP_SECRET`：上传本地 PNG 时必需。

脚本不会打印上述变量的值。任何错误只包含阶段、HTTP 状态、飞书错误码和截断后的消息。

## 发送顺序

1. 校验 JSON 和中文特性。
2. 发送交互卡片到 Webhook。
3. 若传入 `--image`，使用 App ID/Secret 获取 tenant access token。
4. 调用 `/im/v1/images` 上传 PNG，取得 `image_key`。
5. 通过同一 Webhook 发送图片消息。

先使用 `--dry-run` 检查卡片 JSON；该模式不读取飞书配置，也不会发送网络请求。若第三步以后失败，卡片可能已发送，脚本会明确说明失败阶段，避免盲目重试造成重复消息。
