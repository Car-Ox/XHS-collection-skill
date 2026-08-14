# XHS Collection Skill

> 小红书采集交付工具包 — 浏览器自动化采集 → OCR 提图 → 结构化 → 飞书云文档交付的完整管线。
> A reusable toolkit for scraping Xiaohongshu (小红书) and delivering structured, image-rich documents — battle-tested on a real 85-item market-event research project.

[中文说明](安装说明.md) · [项目经验](docs/项目回顾与经验.md) · [新项目适配](艺术家项目适配指南.md)

---

## What is this?

A complete pipeline for collecting content from platforms **without a public API** (Xiaohongshu/RED), especially when the key information lives **inside images** rather than text. It connects directly to your already-logged-in Chrome via the Chrome DevTools Protocol (CDP), so you keep your login session and avoid re-authentication.

The pipeline: **search → extract → download images → OCR → structure → verify → dedupe → map images → generate Feishu (Lark) cloud document**.

## Features

- **CDP browser automation** — drive your own logged-in Chrome, no cookie export, no separate headless browser.
- **Image OCR** — extract text embedded in images (posters, price lists, schedules) with RapidOCR.
- **Structured output** — JSON lines intermediate tables + Markdown detail file.
- **Feishu cloud document** — auto-generate a hierarchical doc with embedded images via `lark-cli`.
- **Resumable & rate-limited** — seen-note dedupe and request throttling to avoid anti-bot bans.

## Project Structure

```
XHS-collection-skill/
├── README.md                     # this file
├── 安装说明.md                    # setup guide (Chinese)
├── 艺术家项目适配指南.md           # adapting to a new project (Chinese)
├── LICENSE                       # MIT
├── docs/
│   ├── 项目规范模板.md             # field spec / collection priority / validation rules
│   └── 项目回顾与经验.md           # post-mortem: 8 pain points, fixes, pipeline, lessons
├── skill-web-access/             # the browser-automation skill (install to ~/.workbuddy/skills/web-access/)
│   ├── SKILL.md
│   ├── config.env
│   ├── references/site-patterns/xiaohongshu.md   # ★ Xiaohongshu scraping know-how
│   └── scripts/                  # CDP proxy etc.
├── scripts/                      # collection & delivery scripts (Python)
│   ├── xhs_harvest.py            # search → extract → download images
│   ├── ocr_notes.py              # batch OCR of downloaded images
│   ├── xhs_poster_search.py      # in-site search for poster cover images
│   ├── parse_classify.py         # parse detail file → structured → classify
│   ├── gen_feishu_xml.py         # generate Feishu doc XML
│   ├── set_images.py             # write image fields back
│   └── _fix_paths.py             # normalize paths
└── data-template/                # data directory convention (raw / activities / images)
```

## Prerequisites

| Component | Requirement |
|---|---|
| Node.js | 22+ (native WebSocket) |
| Chrome / Edge | installed, logged into Xiaohongshu |
| Python | 3.10+ |
| RapidOCR | `rapidocr_onnxruntime` |
| Feishu connector | authorized (`lark-cli`), only for Feishu doc delivery |

## 🚀 One-Line Install（丢给 AI 自动安装）

把下面这段**整段复制**，直接发给你的 AI 助手（WorkBuddy / Claude Code 等），它会自动完成全部安装：

```text
请帮我安装"小红书采集工具包 XHS Collection Skill"（GitHub: https://github.com/Car-Ox/XHS-collection-skill）。按顺序执行：

1. 克隆仓库：git clone https://github.com/Car-Ox/XHS-collection-skill
2. 把仓库里的 skill-web-access/ 整个目录复制到本机技能目录：
   - Windows：C:\Users\<你的用户名>\.workbuddy\skills\web-access\
   - macOS / Linux：~/.workbuddy/skills/web-access/
3. 浏览器准备（二选一，需保持小红书已登录）：
   - 打开 chrome://inspect/#remote-debugging 并勾选"允许对此浏览器实例进行远程调试"；或
   - 用 chrome --remote-debugging-port=9222 重启 Chrome
4. 安装中文 OCR 依赖（独立虚拟环境）：
   python -m venv .venv
   Windows 执行：.venv\Scripts\pip install rapidocr_onnxruntime
   macOS/Linux 执行：.venv/bin/pip install rapidocr_onnxruntime
5. 验证浏览器连接：node skill-web-access/scripts/check-deps.mjs（应返回 exit 0）

装好后，告诉我如何用 scripts/xhs_harvest.py 开始采集。
```

## Installation

```bash
# 1. Install the browser-automation skill
#    copy skill-web-access/ to ~/.workbuddy/skills/web-access/   (Windows: C:\Users\<you>\.workbuddy\skills\web-access\)

# 2. Allow CDP debugging in Chrome (one-time)
#    open chrome://inspect/#remote-debugging → enable "Allow remote debugging for this browser instance"
#    or restart Chrome with:  chrome.exe --remote-debugging-port=9222

# 3. Python OCR deps (isolated venv)
python -m venv .venv
.venv/Scripts/pip install rapidocr_onnxruntime   # Windows
# .venv/bin/pip install rapidocr_onnxruntime      # macOS/Linux

# 4. Verify CDP connectivity
node skill-web-access/scripts/check-deps.mjs
```

> ⚠️ Some sites detect browser automation aggressively and may risk account bans. Built-in protections exist but cannot fully prevent this.

## Quick Start

```bash
# ① collect: search Xiaohongshu + download note images
python scripts/xhs_harvest.py '["keyword1","keyword2"]' artist 50 notes_artist.jsonl

# ② OCR: extract text from downloaded images
.venv/Scripts/python scripts/ocr_notes.py notes_artist.jsonl

# ③ read OCR text → parse into structured records
# ④ cross-verify + dedupe
# ⑤ generate Feishu XML → precheck → create
```

## Scripts

| Script | Purpose | Needs field changes? |
|---|---|---|
| `xhs_harvest.py` | search + extract + download images | No (keywords via CLI) |
| `ocr_notes.py` | batch OCR | No |
| `_fix_paths.py` | normalize path separators | No |
| `xhs_poster_search.py` | in-site search for cover images | Minor (detail filename + field name) |
| `set_images.py` | write image fields back | Minor (detail filename) |
| `parse_classify.py` | parse → structure → classify | **Yes** (fields, category enum) |
| `gen_feishu_xml.py` | generate Feishu XML | **Yes** (title, hierarchy, fields) |

> Rule of thumb: `xhs_harvest.py` + `ocr_notes.py` are the **reusable engine** — don't touch. `parse_classify.py` + `gen_feishu_xml.py` are the **business-field layer** — rewrite fields per project.

## Key Lessons (from a real project)

1. **Sub-agents only for pure-text tasks.** Anything with "start background process → wait for notification → continue" must run in the main session (sub-agent processes were dropped mid-run — the biggest pitfall).
2. **Single logged-in session = serial collection.** Parallel scraping of one browser triggers anti-bot bans, not speed.
3. **Modularize long tasks + checkpoints + feedback per batch.** If stuck >5 min, stop and re-check the approach.
4. **Image info → OCR is mandatory.** Local-image OCR reverse-lookup is the highest-yield way to find posters, far better than web image search.
5. **Route around anti-bot when possible** (e.g. skip captcha'd aggregator → use official/media text sources).
6. **Honest data labeling** — mark "未披露" (undisclosed) instead of fabricating; state reasoning for any inference.
7. **Precheck before delivery** — run `lark-cli docs +script parse` before `docs +create` to catch missing local images / non-HTTPS URLs early.

## Background

Built from a real project that catalogued **85 market/fair events (上海 51 / 杭州 34)** over 2026-08-13 ~ 10-07, with 81/85 poster images, delivered as a Feishu cloud document. The full post-mortem is in [`docs/项目回顾与经验.md`](docs/项目回顾与经验.md).

## License

[MIT](LICENSE) — includes the `web-access` skill (MIT, by [eze-is/web-access](https://github.com/eze-is/web-access)) and original scripts/docs.

---

**中文速览**：这是从真实项目沉淀的小红书采集+飞书交付工具包。无公开 API 时用 CDP 直连已登录浏览器采集，图片关键信息用 OCR 提取，最终生成飞书云文档。详见 [安装说明](安装说明.md) 与 [项目经验](docs/项目回顾与经验.md)。
