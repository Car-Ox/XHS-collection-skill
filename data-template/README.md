# 数据产物暂存区（data/）

本目录是「上海 & 杭州 市集活动盘点」任务的**中间产物暂存地**，与最终交付物（飞书云文档）分离，便于过程管理、去重、复用与二次分析。

## 目录结构

```
data/
├── raw/            # ① 原始采集产物（小红书笔记原文 + OCR 文本）
│   ├── notes_<线>.jsonl           # 每条一行：笔记标题/作者/文案/图片URL/本地图片路径等元信息
│   ├── notes_<线>.jsonl.ocr.txt   # OCR 文本块：每个笔记的文案 + 每张图 OCR 出的文字
│   └── notes_<线>.jsonl.seen      # 已采集笔记 ID（去重用，脚本自动维护）
├── activities/     # ② 结构化活动记录（从 OCR/文案解析出的每一条市集活动）
│   └── <线>_activities.jsonl      # 每行一条活动：名称/城市/区/地点/起止/类型/规模/费用/来源
└── images/         # ③ 风格图（主视觉图 + 现场照）
    ├── shanghai/<笔记id>/0.webp ...
    └── hangzhou/<笔记id>/0.webp ...
```

## 各线的约定

| 线 | raw 文件 | activities 文件 | 城市 |
|---|---|---|---|
| 上海线 | notes_shanghai.jsonl | shanghai_activities.jsonl | 上海 |
| 杭州线 | notes_hangzhou.jsonl | hangzhou_activities.jsonl | 杭州 |
| 主题补充 | notes_theme.jsonl | theme_activities.jsonl | 两城 |

## 处理链路

1. `scripts/xhs_harvest.py` → 小红书搜索 + 打开笔记 + 下载图片 → 写入 `data/raw/` 与 `data/images/`
2. `scripts/ocr_notes.py` → 对图片 OCR → 写入 `data/raw/*.ocr.txt`
3. 解析 OCR/文案 → 结构化活动 → 写入 `data/activities/`
4. 最终合并去重 → 生成飞书云文档（不在此目录）

> 本目录为过程暂存，最终交付物为飞书云文档；数据以官方最新信息为准。
