# -*- coding: utf-8 -*-
import json, os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(BASE, "data", "activities", "image_map.json")
m = json.load(open(MAP, encoding="utf-8"))
prefix = BASE.replace("\\", "/")
fixed = 0
for name, v in m.items():
    for k in ("poster", "venue"):
        val = v.get(k)
        if not (val and isinstance(val, str)):
            continue
        val = val.replace("\\", "/")  # 先统一正斜杠
        if val.startswith(prefix):
            val = val[len(prefix):].lstrip("/")
            fixed += 1
        v[k] = val
json.dump(m, open(MAP, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("修正绝对路径字段数:", fixed)
