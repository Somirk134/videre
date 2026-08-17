# videre

让纯文本 LLM(如 DeepSeek、各种推理模型)在任何 agent 里都能"看"图片。

原理是视觉桥接:一个零依赖脚本把图片编码后发给 OpenAI 兼容的多模态 API,
拿回文字描述,再让文本模型消费这段描述继续推理。**模型看到的是翻译后的文字,
不是像素本身**——这是当前所有"给纯文本模型加视觉"方案的通用做法。

## 特性

- 纯 Python 标准库(Python 3.8+),无任何依赖,Windows / macOS / Linux 通用
- 支持本地图片、多图、http(s) 图片 URL
- 兼容任何 OpenAI `chat/completions` 协议的多模态 API(OpenAI、中转站、Qwen-VL、GLM-4V、Gemini 兼容层等)
- 配置三通道:CLI 参数 > 环境变量 > config.json
- 以 Cursor/Claude 等 Agent Skill 形式封装,装到全局 `~/.cursor/skills/` 即可跨项目使用

## 安装

```bash
# 个人全局安装(Cursor 与多数 agent 工具均读取此目录)
git clone <this-repo> ~/.cursor/skills/videre
cd ~/.cursor/skills/videre

# 配置视觉后端
cp config.example.json config.json
# 编辑 base_url / api_key / model
```

其他 agent 工具如支持 SKILL.md,将该目录复制到其 skills 目录即可。

## 快速开始

```bash
python describe_image.py screenshot.png
python describe_image.py a.png b.png
python describe_image.py https://example.com/diagram.png
python describe_image.py --prompt "把图中所有文字原样转录出来" ui.png
```

成功时 stdout 输出图片的文字描述,退出码 0;
失败时 stderr 输出原因,退出码 1(配置/输入)/ 2(网络)/ 3(上游 API 错误)。

## 配置

优先级从低到高:

1. `config.json`(脚本同目录,或 `--config` 指定)
2. 环境变量:`VIDERE_BASE_URL` / `VIDERE_API_KEY` / `VIDERE_MODEL` / `VIDERE_PROMPT` / `VIDERE_MAX_TOKENS` / `VIDERE_TIMEOUT`
3. CLI 参数:`--base-url` / `--api-key` / `--model` / `--prompt` / `--max-tokens` / `--timeout` / `--detail`

```json
{
  "base_url": "https://api.openai.com/v1",
  "api_key": "sk-...",
  "model": "gpt-4o",
  "prompt": "请详细描述这张图片的内容……",
  "max_tokens": 2048,
  "timeout": 120
}
```

## 常见问题

- **为什么不是把图片直接发给我的主模型?** 因为主模型(如 DeepSeek)在模型层
  不接受图像输入,这是能力边界,任何包装都无法绕过;桥接是唯一通用解法。
- **文字密集的截图看不准?** 换更强的多模态模型,或用 `--prompt` 指定"逐字转录"。
- **不想读本地文件/想传 URL?** 直接传 URL 参数,脚本会原样转发。

## License

MIT