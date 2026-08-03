# GitHub Trending Brief

自动生成 GitHub Trending 日榜、周榜和月榜 Top 10 中文简报，并按需推送到飞书。

项目地址：<https://github.com/rubyliuuy/github-trending-brief>

## 功能特性

- 按 GitHub Trending 页面原始顺序生成日、周、月 Top 10，不按 Star 或 Fork 重新排序。
- 输出项目中文特性、周期 Star 增长、总 Star、Fork 和仓库链接。
- 支持定时任务与 Prompt 关键词触发；星期日追加周榜，月末追加月榜，同一天可生成三份简报。
- 生成 JSON、Markdown、HTML 和 PNG；日榜、周榜、月榜分别使用蓝、紫、橙金色调。
- 长项目名自动缩小字号，图片中完整显示，不使用省略号截断。
- 周榜和月榜额外生成约 300 字技术趋势洞察，提供技术负责人可直接复述的谈资与话术。
- 支持飞书推送：榜单发送图片或交互卡片，趋势洞察发送普通文本。
- 抓取失败时不复用旧数据或补造榜单，凭据仅从环境变量读取。

## Skill 安装

### Agent Skills（推荐）

```bash
npx skills add rubyliuuy/github-trending-brief -g
```

### Codex（推荐）

在 Codex 中调用内置安装器：

```text
$skill-installer
请从 https://github.com/rubyliuuy/github-trending-brief 安装 github-daily-brief
```

也可以手动安装到 Codex 支持的用户级 Skill 目录：

```bash
git clone https://github.com/rubyliuuy/github-trending-brief.git ~/.agents/skills/github-daily-brief
```

安装后新建 Codex 任务；若 Skill 未出现，请重启 Codex。参见 [Codex Skills 官方文档](https://learn.chatgpt.com/docs/build-skills#where-to-save-skills)。

### Cursor（推荐）

```bash
git clone https://github.com/rubyliuuy/github-trending-brief.git
```

然后在 Cursor 中将 `SKILL.md` 添加为项目 Skill。

### Claude Code

```bash
# 方式一：通过 Agent Skills 安装（推荐）
npx skills add rubyliuuy/github-trending-brief -g

# 方式二：手动安装
git clone https://github.com/rubyliuuy/github-trending-brief.git ~/.claude/skills/github-daily-brief
```

### OpenClaw / ClawHub

```bash
git clone https://github.com/rubyliuuy/github-trending-brief.git ~/.agents/skills/github-daily-brief
```

### Gemini CLI

```bash
git clone https://github.com/rubyliuuy/github-trending-brief.git
```

在 Gemini CLI 项目中加载仓库根目录的 `SKILL.md`。

### 通用 Agent

任何能够读取 `SKILL.md` 并执行 Python、Shell 命令的 Agent 均可使用本 Skill。
