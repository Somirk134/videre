<div align="center">

# 👁️ Videre

**给纯文本 LLM 装上"眼睛" — Give eyes to text-only LLMs**

让 DeepSeek、推理模型等不支持图像输入的模型,在任意 agent 中都能"看"图片。
A zero-dependency script + Agent Skill that bridges images to any OpenAI-compatible vision model.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](describe_image.py)
[![Dependencies](https://img.shields.io/badge/Dependencies-0-brightgreen.svg)]()
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)]()
[![Protocol](https://img.shields.io/badge/Protocol-OpenAI%20Compatible-orange.svg)]()

</div>

---

## 为什么需要 Videre? / Why Videre?

你的主模型(如 DeepSeek)在**模型层面**就不接受图像输入——这是能力边界,任何包装都无法绕过。
Videre 用**视觉桥接**解决这个问题:图片交给一个多模态模型翻译成文字,再交给你的纯文本模型继续推理。

> 模型"看到"的是翻译后的文字,不是像素本身。
> What the text-only model "sees" is the translated description, not the pixels.

## 工作原理 / How It Works

```
+----------+    base64    +---------------------------+    JSON 提取    +------------+
| 图片文件  | ───────────▶ |     多模态视觉模型         | ───────────────▶ |  纯文本 LLM  |
| 图片 URL  |   chat/completions  (GPT-4o / Qwen-VL / GLM-4V / Gemini…)  |  (DeepSeek) |
+----------+             +---------------------------+                 +------------+
```

## 特性 / Features

- **零依赖** — 纯 Python 标准库(Python 3.8+),无需 `pip install`,开箱即用
- **跨平台** — Windows / macOS / Linux 通用
- **多输入** — 本地图片、多图、http(s) 图片 URL 均支持
- **后端无关** — 兼容任何 OpenAI `chat/completions` 协议的多模态 API
- **三级配置** — CLI 参数 > 环境变量 > config.json,灵活覆盖
- **Agent Skill 就绪** — 内置 `SKILL.md`,装到全局即可被 Cursor / Claude Code 等 agent 自动使用

## 快速开始 / Quick Start

```bash
python describe_image.py screenshot.png
```

输出图片的文字描述到 stdout。完整用法见下文。

## 安装 / Installation

```bash
# 个人全局安装(Cursor 与多数 agent 工具均读取此目录)
git clone https://gitee.com/lancemorii-git/videre.git ~/.cursor/skills/videre
cd ~/.cursor/skills/videre

# 配置视觉后端(一次性)
cp config.example.json config.json
# 编辑 base_url / api_key / model 三项
```

其他支持 `SKILL.md` 的 agent 工具,将该目录复制到其 skills 目录即可复用。

## 配置 / Configuration

配置优先级从低到高:

| 优先级 | 来源 | 示例 |
| ------ | ---- | ---- |
| 1 | `config.json`(脚本同目录,或 `--config` 指定) | `config.json` |
| 2 | 环境变量(`VIDERE_*`) | `VIDERE_BASE_URL`、`VIDERE_API_KEY`、`VIDERE_MODEL`、`VIDERE_PROMPT`、`VIDERE_MAX_TOKENS`、`VIDERE_TIMEOUT` |
| 3 | CLI 参数 | `--base-url`、`--api-key`、`--model`、`--prompt`、`--max-tokens`、`--timeout`、`--detail` |

```json
{
  "base_url": "https://api.openai.com/v1",
  "api_key": "sk-...",
  "model": "gpt-4o",
  "prompt": "请详细描述这张图片的内容。如果是界面截图，请逐项列出所有可见的文字、按钮、输入框与布局结构；如果是图表或流程图，请说明结构和数据关系；如果是不清晰的图像，请说明你看到的一切。输出使用与图片内容相同的语言。",
  "max_tokens": 2048,
  "timeout": 120
}
```

## 用法 / Usage

```bash
# 单张本地图片
python describe_image.py path/to/image.png

# 多张图片(输出中按顺序编号)
python describe_image.py a.png b.png c.png

# 图片 URL
python describe_image.py https://example.com/diagram.png

# 自定义指令(例如"逐字转录界面文字")
python describe_image.py --prompt "Read all text in this image exactly" ui.png
```

**退出码**:`0` 成功 | `1` 配置/输入错误 | `2` 网络错误 | `3` 上游 API 错误。
成功时 stdout 输出描述;失败时 stderr 输出原因。

## 作为 Agent Skill 使用 / Use as an Agent Skill

在配置好视觉后端后,agent 会在你要求"看图 / 识图 / 看下这张截图"时自动调用本脚本。
agent 会把返回的文字描述**当作自己亲眼所见**继续推理、引用、执行——视觉模型只是翻译官,分析判断由你的主模型完成。

## 常见问题 / FAQ

<details>
<summary>为什么不能直接把图片发给我的主模型?</summary>

因为主模型(如 DeepSeek)在模型层不接受图像输入,这是能力边界。视觉桥接是目前唯一通用的解法:图片 → 多模态模型翻译 → 文本模型推理。
</details>

<details>
<summary>文字密集的截图识别不准怎么办?</summary>

换更强的多模态模型,或用 `--prompt` 明确要求"逐字转录"。截图类任务推荐 4o 级别的视觉模型。
</details>

<details>
<summary>想传 URL 图片但不方便下载?</summary>

直接传 URL 参数,脚本会原样转发给视觉模型。
</details>

<details>
<summary>会泄露 API Key 吗?</summary>

`config.json` 仅保存在本地,脚本不会上传任何配置。请勿将 `config.json` 提交到公共仓库。
</details>

## Roadmap

- [ ] 支持输出结构化结果(JSON 模式),便于程序化消费
- [ ] 支持视觉模型流式输出
- [ ] 截图工具集成(自动截取屏幕再识别)
- [ ] 多后端自动故障切换

## 贡献 / Contributing

欢迎提交 Issue 与 PR。请保持零依赖、跨平台、向后兼容的原则。

## License

[MIT](LICENSE)