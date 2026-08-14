#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
对已采集的小红书笔记图片做 OCR，产出可解析的文本块。
输入：data/tables/{out}.jsonl （由 xhs_harvest.py 生成）
输出：data/tables/{out}.ocr.txt —— 每个笔记一段，含标题/作者/时间/链接/文案/每张图 OCR 文本
依赖：rapidocr_onnxruntime（已装入 managed venv）
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = os.path.join(BASE, "data", "raw")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "notes_shanghai.jsonl"
    jsonl = os.path.join(TABLES, out)
    ocr_out = os.path.join(TABLES, out + ".ocr.txt")
    if not os.path.exists(jsonl):
        print(f"no file {jsonl}")
        return
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR()
    with open(jsonl, "r", encoding="utf-8") as f:
        notes = [json.loads(l) for l in f if l.strip()]
    with open(ocr_out, "w", encoding="utf-8") as w:
        for idx, n in enumerate(notes):
            w.write(f"\n===== NOTE {idx} =====\n")
            w.write(f"TITLE: {n.get('title')}\n")
            w.write(f"AUTHOR: {n.get('author')} | TIME: {n.get('time')} | LOC: {n.get('ipLocation')}\n")
            w.write(f"URL: {n.get('_url')}\n")
            w.write(f"DESC: {n.get('desc')}\n")
            paths = n.get("_image_paths", [])
            for i, p in enumerate(paths):
                if not os.path.exists(p):
                    continue
                try:
                    res, _ = ocr(p)
                except Exception as e:
                    w.write(f"[IMG {i}] OCR_ERROR {e}\n")
                    continue
                w.write(f"[IMG {i}] {os.path.basename(p)}\n")
                if res:
                    for line in res:
                        w.write(line[1] + "\n")
                else:
                    w.write("(no text)\n")
            print(f"[ocr] {idx} {n.get('title','')[:30]} imgs={len(paths)}", flush=True)
    print(f"DONE -> {ocr_out}")


if __name__ == "__main__":
    main()
