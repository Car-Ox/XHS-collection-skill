# -*- coding: utf-8 -*-
"""读取 classified.json，按 城市-类型-活动 生成飞书文档 XML"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "data", "activities", "classified.json")
DRAFT = os.path.join(BASE, "draft_ff7629c8_folder", "draft.xml")

data = json.load(open(SRC, encoding="utf-8"))
tree = data["tree"]

TYPE_ORDER = ["文创/手作", "美食/餐饮", "非遗/民俗", "宠物", "艺术/设计",
              "音乐/演艺", "二次元/潮流", "亲子/遛娃", "复古/古着", "运动", "综合", "其他"]

def esc(s):
    if s is None:
        return ""
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def https(u):
    # 飞书远程图片仅允许 HTTPS，统一升级
    if u.startswith("http://"):
        return "https://" + u[len("http://"):]
    return u

def img_tag(poster):
    """主视觉图：本地路径/网络URL/空置"""
    if not poster or poster == "空置":
        return None
    if poster.startswith("http"):
        return f'<img href="{https(poster)}" width="400" caption="主视觉"/>'
    return f'<img path="@./{poster}" width="400" caption="主视觉"/>'

def venue_tag(venue):
    if not venue or venue == "空置":
        return None
    if venue.startswith("http"):
        return f'<img href="{https(venue)}" width="400" caption="场地图"/>'
    return f'<img path="@./{venue}" width="400" caption="场地图"/>'

lines = []
lines.append('<title>上海 &amp; 杭州 市集活动盘点（2026.8.13–10.7）</title>')
lines.append('<p>共收录 <b>85 场</b>市集活动（上海 51 / 杭州 34），覆盖 2026.8.13–10.7 窗口期。按「城市 → 类型 → 具体活动」三级分类。字段标注：<b>未披露</b>＝来源未公布；<b>推断</b>＝有依据的推断；<b>（官方/招标公告）</b>＝已交叉验证。信息以官方最新为准。</p>')
lines.append('<p>图片说明：主视觉海报 81/85 场已有图（本地图或网络图），4 场待补；场地图仅 3 场有图，其余待补。</p>')
lines.append('<hr/>')

for city in ["上海", "杭州"]:
    if city not in tree:
        continue
    lines.append(f'<h1 seq="auto">{esc(city)}</h1>')
    types = tree[city]
    # 按固定顺序输出类型
    ordered_types = [t for t in TYPE_ORDER if t in types] + [t for t in types if t not in TYPE_ORDER]
    for t in ordered_types:
        lst = types[t]
        lines.append(f'<h2 seq="auto">{esc(t)}</h2>')
        # 活动按时间排序：有明确开始日期的在前
        def time_key(a):
            tm = a.get("time", "")
            m = __import__("re").search(r"(\d{4}\.\d{2}\.\d{2})", tm)
            if m:
                return m.group(1)
            m2 = __import__("re").search(r"(\d{4}\.\d{2})", tm)
            if m2:
                return m2.group(1) + ".00"
            return "9999.99"
        lst_sorted = sorted(lst, key=time_key)
        for a in lst_sorted:
            lines.append(f'<h3 seq="auto">{esc(a["name"])}</h3>')
            # 主视觉图
            it = img_tag(a.get("poster"))
            if it:
                lines.append(it)
            else:
                lines.append('<p><b>主视觉</b>：待补</p>')
            # 场地图
            vt = venue_tag(a.get("venue"))
            if vt:
                lines.append(vt)
            # 字段
            loc = a.get("location") or "未披露"
            if a.get("district"):
                loc = f'{a["district"]} · {loc}'
            lines.append(f'<p><b>地点</b>：{esc(loc)}</p>')
            lines.append(f'<p><b>时间</b>：{esc(a.get("time") or "未披露")}</p>')
            lines.append(f'<p><b>类型</b>：{esc("、".join(a.get("types", [])))}</p>')
            lines.append(f'<p><b>规模</b>：{esc(a.get("scale") or "未披露")}　｜　<b>费用</b>：{esc(a.get("fee") or "未披露")}</p>')
            lines.append(f'<p><b>简介</b>：{esc(a.get("desc") or "")}</p>')
            lines.append(f'<p><b>来源</b>：{esc(a.get("source") or "")}</p>')

xml = "\n".join(lines)
open(DRAFT, "w", encoding="utf-8").write(xml)
print("XML 已生成:", DRAFT)
print("总行数:", len(lines))
print("含 img 数:", xml.count("<img "))
