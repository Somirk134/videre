---
name: videre
description: >
  Lets any text-only model "see" images by translating them into text via a
  vision-capable model. Use when the user asks you to look at / read / analyze
  an image, screenshot, diagram, UI mockup, photo, or PDF-like picture, or
  pastes an image path — especially when your own model does not accept image
  input. Requires Python 3.8+ and one OpenAI-compatible vision API.
---

# Videre

## What this is

You (the agent) run a script that sends the image to a vision-capable model
(OpenAI-compatible `/chat/completions` endpoint) and gets back a plain-text
description. Treat that text **as if you had seen the image**: reason over it,
quote from it, act on it. The vision model is a translator, not a judge — the
analysis is yours.

## When to use

- User says "看图 / 识图 / 看下这张截图 / read this image / what's in this screenshot".
- User pastes or references an image path, drags an image into the chat.
- A task involves UI mockups, diagrams, charts, handwritten notes, or photos.

Do **not** read the binary image with your file-read tool first if your model
is text-only — call the script directly.

## Configuration

One-time setup (see `config.example.json`):

```bash
cp config.example.json config.json
# edit config.json: base_url, api_key, model
```

Or configure via environment variables `VIDERE_BASE_URL`, `VIDERE_API_KEY`,
`VIDERE_MODEL`. CLI flags `--base-url/--api-key/--model` override both.

Test it:

```bash
python describe_image.py --model <vision-model> <image.png>
```

## Usage

```bash
# single image
python describe_image.py path/to/image.png

# multiple images (numbered in output)
python describe_image.py a.png b.png

# image from a URL
python describe_image.py https://example.com/diagram.png

# custom instruction (e.g. "transcribe all text verbatim")
python describe_image.py --prompt "Read all text in this image exactly" ui.png
```

The script resolves the path relative to the current working directory.

## How to answer

1. Run the script with the image path(s) and the user's intent folded into
   `--prompt` when helpful (e.g. transcribe, compare, extract data).
2. Read the description from stdout.
3. Answer the user based on that description, in the language of the user's
   request. Cite specifics from the description.
4. If the script fails: check stderr for the reason (missing config, wrong
   key, network). Report the failure to the user plainly, with the fix.

## Notes

- Output quality depends on the vision model configured — use a strong
  multimodal model for screenshots with dense text.
- The prompt is a single user turn; the vision model never sees conversation
  history. Put all needed context in `--prompt`.
- On error the script exits non-zero and prints a short message to stderr.