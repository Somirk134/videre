#!/usr/bin/env python3
"""videre: let any text-only LLM "see" images through a vision model.

Sends one or more local image files (or http(s) URLs) to an OpenAI-compatible
vision endpoint and prints the returned textual description to stdout, so a
non-vision model can consume the image content as plain text.

Pure standard library. Requires Python 3.8+.

Config resolution order (lowest to highest):
  config.json (next to this script, or --config)
  environment variables: VIDERE_BASE_URL / _API_KEY / _MODEL / _PROMPT / _MAX_TOKENS / _TIMEOUT
  CLI flags

Usage:
  python describe_image.py screenshot.png
  python describe_image.py --model gpt-4o --prompt "Read the UI text" ui.png
  python describe_image.py a.png b.png

Exit codes:
  0 success, 1 usage/config error, 2 network error, 3 upstream API error
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG_FILE = Path(__file__).resolve().parent / "config.json"

DEFAULT_PROMPT = (
    "请详细描述这张图片的内容。如果是界面截图，请逐项列出所有可见的文字、按钮、"
    "输入框与布局结构；如果是图表或流程图，请说明结构和数据关系；如果是不清晰的图像，"
    "请说明你看到的一切。输出使用与图片内容相同的语言。"
)


def load_config(cli_config: str | None) -> dict:
    config: dict = {}
    path = Path(cli_config) if cli_config else CONFIG_FILE
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            sys.exit(f"config error: cannot parse {path}: {exc}")
        if not isinstance(config, dict):
            sys.exit(f"config error: {path} must contain a JSON object")
    return config


def env_fallback(config: dict) -> dict:
    mapping = {
        "base_url": "VIDERE_BASE_URL",
        "api_key": "VIDERE_API_KEY",
        "model": "VIDERE_MODEL",
        "prompt": "VIDERE_PROMPT",
        "max_tokens": "VIDERE_MAX_TOKENS",
        "timeout": "VIDERE_TIMEOUT",
    }
    for key, env_name in mapping.items():
        if key not in config and os.environ.get(env_name):
            config[key] = os.environ[env_name]
    return config


def resolve_config(args: argparse.Namespace) -> dict:
    config = env_fallback(load_config(args.config))
    overrides = {
        "base_url": args.base_url,
        "api_key": args.api_key,
        "model": args.model,
        "prompt": args.prompt,
        "max_tokens": args.max_tokens,
        "timeout": args.timeout,
    }
    for key, value in overrides.items():
        if value is not None:
            config[key] = value
    return config


def validate_config(config: dict) -> dict:
    missing = [key for key in ("base_url", "api_key", "model") if not config.get(key)]
    if missing:
        sys.exit(
            "config error: missing required keys: "
            + ", ".join(missing)
            + ". Set them in config.json, environment variables "
            "(VIDERE_*), or CLI flags."
        )
    config["base_url"] = str(config["base_url"]).rstrip("/")
    config["max_tokens"] = int(config.get("max_tokens") or 2048)
    config["timeout"] = float(config.get("timeout") or 120)
    config["prompt"] = str(config.get("prompt") or DEFAULT_PROMPT)
    return config


def is_url(value: str) -> bool:
    return value.startswith(("http://", "https://"))


def build_image_parts(paths: list[str], detail: str) -> list[dict]:
    parts: list[dict] = []
    for index, path in enumerate(paths):
        if is_url(path):
            parts.append({"type": "image_url", "image_url": {"url": path, "detail": detail}})
            continue
        file_path = Path(path)
        if not file_path.is_file():
            sys.exit(f"input error: file not found: {path}")
        mime, _ = mimetypes.guess_type(str(file_path))
        if mime is None or not mime.startswith("image/"):
            mime = "image/png"
        try:
            payload = base64.b64encode(file_path.read_bytes()).decode("ascii")
        except OSError as exc:
            sys.exit(f"input error: cannot read {path}: {exc}")
        label = f" (image {index + 1}/{len(paths)})" if len(paths) > 1 else ""
        parts.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{mime};base64,{payload}",
                    "detail": detail,
                },
            }
        )
        print(f"[videre] attached {path}{label}", file=sys.stderr)
    return parts


def build_endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def call_vision(config: dict, parts: list[dict]) -> str:
    endpoint = build_endpoint(config["base_url"])
    body = {
        "model": config["model"],
        "max_tokens": config["max_tokens"],
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": config["prompt"]}, *parts],
            }
        ],
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config['api_key']}",
            "User-Agent": "videre/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=config["timeout"]) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"api error {exc.code} from {endpoint}: {detail}")
    except urllib.error.URLError as exc:
        sys.exit(f"network error: {exc.reason}")
    except TimeoutError:
        sys.exit(f"network error: request timed out after {config['timeout']}s")

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        sys.exit(
            f"api error: endpoint {endpoint} returned non-JSON response "
            f"({len(raw)} bytes): {raw[:300]}"
        )

    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        sys.exit(f"api error: unexpected response shape: {json.dumps(result)[:500]}")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Describe image(s) via an OpenAI-compatible vision API.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("images", nargs="+", help="local image paths or http(s) URLs")
    parser.add_argument("--config", help="path to a JSON config file")
    parser.add_argument("--base-url", dest="base_url", help="OpenAI-compatible API base URL")
    parser.add_argument("--api-key", dest="api_key", help="API key")
    parser.add_argument("--model", help="vision model name")
    parser.add_argument("--prompt", help="instruction sent to the vision model")
    parser.add_argument("--max-tokens", type=int, help="max tokens in the description")
    parser.add_argument("--timeout", type=float, help="request timeout in seconds")
    parser.add_argument(
        "--detail",
        default="auto",
        choices=["auto", "low", "high"],
        help="image detail hint (OpenAI-compatible)",
    )
    args = parser.parse_args()

    config = validate_config(resolve_config(args))
    parts = build_image_parts(args.images, args.detail)
    description = call_vision(config, parts)
    print(description)


if __name__ == "__main__":
    main()