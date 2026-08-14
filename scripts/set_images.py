#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把 image_map.json（活动名 -> 主视觉/场地图）写回市集活动明细.md。
可重复：每次收集到图片，往 image_map.json 里加一条，再跑本脚本即可同步。
主视觉/场地图 取值：本地相对路径、图片 URL、或 "空置"。
"""
import json, re, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(BASE, "市集活动明细.md")
MAP = os.path.join(BASE, "data", "activities", "image_map.json")

def main():
    m = json.load(open(MAP, encoding="utf-8")) if os.path.exists(MAP) else {}
    txt = open(MD, encoding="utf-8").read()
    blocks = re.split(r"\n(?=### )", txt)
    out = []
    for b in blocks:
        mm = re.search(r"^### \d+\. (.*)$", b, re.M)
        if not mm:
            out.append(b); continue
        name = mm.group(1).strip()
        if name in m:
            poster = m[name].get("poster", "空置") or "空置"
            venue = m[name].get("venue", "空置") or "空置"
            # 替换已有字段，无则追加
            if "- **主视觉**：" in b:
                b = re.sub(r"- \*\*主视觉\*\*：.*", lambda _: "- **主视觉**：" + poster.replace("\\", "/"), b)
            else:
                b = b.rstrip() + f"\n- **主视觉**：{poster}"
            if "- **场地图**：" in b:
                b = re.sub(r"- \*\*场地图\*\*：.*", lambda _: "- **场地图**：" + venue.replace("\\", "/"), b)
            else:
                b = b.rstrip() + f"\n- **场地图**：{venue}"
        out.append(b)
    open(MD, "w", encoding="utf-8").write("\n".join(out))
    print(f"已同步 {len(m)} 个活动的图片字段")

if __name__ == "__main__":
    main()
