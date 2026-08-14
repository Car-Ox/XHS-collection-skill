# -*- coding: utf-8 -*-
"""解析市集活动明细.md，按 城市-类型-活动 分类，输出 activities.json"""
import json, re, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(BASE, "市集活动明细.md")
OUT = os.path.join(BASE, "data", "activities", "classified.json")

txt = open(MD, encoding="utf-8").read()
# 按 ### N. 名称 切块
blocks = re.split(r"\n(?=### \d+\. )", txt)

def get_field(b, key):
    m = re.search(rf"- \*\*{key}\*\*：(.*)", b)
    return m.group(1).strip() if m else ""

TYPE_ORDER = ["文创/手作", "美食/餐饮", "非遗/民俗", "宠物", "艺术/设计",
              "音乐/演艺", "二次元/潮流", "亲子/遛娃", "复古/古着", "运动", "综合", "其他"]

acts = []
for b in blocks:
    m = re.search(r"^### \d+\. (.*)$", b, re.M)
    if not m:
        continue
    name = m.group(1).strip()
    city_raw = get_field(b, "城市")
    # 城市：取「·」前的主城市
    city = city_raw.split("·")[0].strip() if city_raw else ""
    district = city_raw.split("·")[1].strip() if "·" in city_raw else ""
    location = get_field(b, "地点")
    time_ = get_field(b, "时间")
    type_raw = get_field(b, "类型")
    # 类型拆分（、或,分隔）
    types = [t.strip() for t in re.split(r"[、,，]", type_raw) if t.strip()]
    scale = get_field(b, "规模")
    fee = get_field(b, "费用")
    desc = get_field(b, "简介")
    source = get_field(b, "来源")
    poster = get_field(b, "主视觉")
    venue = get_field(b, "场地图")
    # 主类型：取第一个出现在标准类型表中的
    primary = types[0] if types else "其他"
    acts.append({
        "name": name, "city": city, "district": district, "location": location,
        "time": time_, "types": types, "primary": primary,
        "scale": scale, "fee": fee, "desc": desc, "source": source,
        "poster": poster, "venue": venue,
    })

# 分类：城市 -> 类型 -> [活动]
from collections import OrderedDict, Counter
tree = OrderedDict()
for a in acts:
    tree.setdefault(a["city"], OrderedDict())
    tree[a["city"]].setdefault(a["primary"], []).append(a)

# 统计
stat = Counter()
for a in acts:
    stat[a["city"]] += 1

print("活动总数:", len(acts))
print("城市分布:", dict(stat))
for city, types in tree.items():
    print(f"\n【{city}】")
    for t, lst in types.items():
        print(f"  {t}: {len(lst)} 场")

json.dump({"tree": tree, "acts": acts}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n已输出:", OUT)
