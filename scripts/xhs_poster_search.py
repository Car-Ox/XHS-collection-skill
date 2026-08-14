#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
对 47 个"主视觉空置"的活动，做小红书站内搜索，找到最匹配的笔记并下载其封面图(图0)作为主视觉。
输出：data/raw/poster_found.json （活动名 -> 本地图片路径）
依赖：CDP proxy localhost:3456
"""
import urllib.request, urllib.parse, json, os, re, time

PROXY = "http://127.0.0.1:3456"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE, "data", "images", "posters")
MD = os.path.join(BASE, "市集活动明细.md")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"


def _req(url, data=None, timeout=40):
    h = {"User-Agent": UA}
    if data is not None:
        h["Content-Type"] = "text/plain; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=h, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def eval_js(target, js):
    b = _req(f"{PROXY}/eval?target={target}", data=js.encode("utf-8"))
    try:
        return json.loads(b.decode("utf-8"))
    except Exception:
        return {"error": b.decode("utf-8", "ignore")[:200]}


def new_tab(url):
    return json.loads(_req(f"{PROXY}/new", data=url.encode("utf-8")).decode())["targetId"]


def close_tab(t):
    try:
        _req(f"{PROXY}/close?target={t}", timeout=10)
    except Exception:
        pass


def navigate(t, url):
    _req(f"{PROXY}/navigate?target={t}", data=url.encode("utf-8"))


def download(url, path):
    if os.path.exists(path):
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.xiaohongshu.com/"})
        with urllib.request.urlopen(req, timeout=40) as r:
            d = r.read()
        if len(d) < 1000:
            return False
        open(path, "wb").write(d)
        return True
    except Exception:
        return False


def norm(s):
    return re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]", "", s)


def search_cards(t, kw):
    q = urllib.parse.quote(kw)
    navigate(t, f"https://www.xiaohongshu.com/search_result?keyword={q}&source=web_explore_feed")
    time.sleep(2.5)
    js = ("JSON.stringify(Array.from(document.querySelectorAll('section.note-item')).map(n=>{"
          "const a=n.querySelector('a[href*=\\'search_result\\']');"
          "const t=n.querySelector('.title');"
          "return a?{href:a.href,title:t?t.innerText.trim():null}:null;}).filter(Boolean))")
    r = eval_js(t, js)
    if r.get("error") or not r.get("value"):
        return []
    try:
        return json.loads(r["value"])
    except Exception:
        return []


def open_note_first_image(url):
    t = new_tab(url)
    try:
        time.sleep(3.5)
        js = ("JSON.stringify((function(){var m=window.__INITIAL_STATE__&&window.__INITIAL_STATE__.note&&window.__INITIAL_STATE__.note.noteDetailMap;"
              "if(!m)return null;var id=location.pathname.split('/')[2];var n=m[id]&&m[id].note;if(!n)return null;"
              "var imgs=[];(n.imageList||[]).forEach(function(i){if(i&&i.urlDefault)imgs.push(i.urlDefault);});"
              "return {title:n.title,imgs:imgs};})())")
        r = eval_js(t, js)
        if r.get("error") or not r.get("value"):
            return None
        return json.loads(r["value"])
    finally:
        close_tab(t)


def pick_best(cards, core):
    nc = norm(core)
    best, bestscore = None, 0
    for c in cards:
        title = c.get("title") or ""
        nt = norm(title)
        if not nc or not nt:
            continue
        # 评分：包含关系优先
        if nc in nt or nt in nc:
            score = min(len(nc), len(nt)) / max(len(nc), len(nt))
        else:
            # 字符重叠
            common = len(set(nc) & set(nt))
            score = common / max(len(set(nc)), 1)
        if score > bestscore:
            bestscore, best = score, c
    return (best, bestscore) if bestscore >= 0.5 else (None, 0)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    txt = open(MD, encoding="utf-8").read()
    blocks = re.split(r"\n(?=### )", txt)
    targets = []
    for b in blocks:
        m = re.search(r"^### \d+\. (.*)$", b, re.M)
        if not m:
            continue
        name = m.group(1).strip()
        if "- **主视觉**：空置" not in b:
            continue
        city = re.search(r"- \*\*城市\*\*：([^·\n]*)", b)
        city = (city.group(1).strip() if city else "").replace(" ·", "")
        core = re.sub(r"[（(].*?[)）]", "", name).strip()
        targets.append((name, city, core))
    print(f"待检索空置活动: {len(targets)}", flush=True)

    st = new_tab("https://www.xiaohongshu.com/explore")
    found = {}
    try:
        for i, (name, city, core) in enumerate(targets):
            kw = f"{city} {core}".strip()
            cards = search_cards(st, kw)
            best, score = pick_best(cards, core)
            if best:
                info = open_note_first_image(best["href"])
                if info and info.get("imgs"):
                    p = os.path.join(OUT_DIR, f"{i:02d}.webp")
                    if download(info["imgs"][0], p):
                        found[name] = p
                        print(f"[hit] {i} {name} <- {info['title'][:30]} (score={score:.2f})", flush=True)
                    else:
                        print(f"[dlfail] {i} {name}", flush=True)
                else:
                    print(f"[noimg] {i} {name}", flush=True)
            else:
                print(f"[nohit] {i} {name} (0 matches)", flush=True)
            time.sleep(2.0)
    finally:
        close_tab(st)
    json.dump(found, open(os.path.join(BASE, "data", "raw", "poster_found.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"DONE 命中 {len(found)}/{len(targets)}", flush=True)


if __name__ == "__main__":
    main()
