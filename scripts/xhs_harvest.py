#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
小红书市集活动采集器（依赖已运行的 CDP Proxy: localhost:3456）
流程：搜索关键词 -> 提取笔记卡片 -> 逐个打开笔记 -> 提取结构化数据 -> 下载图片
输出：data/tables/notes.jsonl （每行一条笔记结构化数据）
图片：data/images/{city}/{noteId}/{idx}.webp
仅用标准库，无第三方依赖。
"""
import urllib.request
import urllib.parse
import json
import os
import sys
import time

PROXY = "http://127.0.0.1:3456"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = os.path.join(BASE, "data", "raw")
IMAGES = os.path.join(BASE, "data", "images")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def _req(url, data=None, timeout=40):
    headers = {"User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "text/plain; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def eval_js(target, js):
    body = _req(f"{PROXY}/eval?target={target}", data=js.encode("utf-8"))
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        return {"value": None, "error": body.decode("utf-8", "ignore")[:200]}


def new_tab(url):
    body = _req(f"{PROXY}/new", data=url.encode("utf-8"))
    return json.loads(body.decode("utf-8"))["targetId"]


def close_tab(target):
    try:
        _req(f"{PROXY}/close?target={target}", timeout=10)
    except Exception:
        pass


def navigate(target, url):
    _req(f"{PROXY}/navigate?target={target}", data=url.encode("utf-8"))


def download(url, path):
    if os.path.exists(path):
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://www.xiaohongshu.com/"})
        with urllib.request.urlopen(req, timeout=40) as r:
            data = r.read()
        if len(data) < 1000:
            return False
        with open(path, "wb") as f:
            f.write(data)
        return True
    except Exception:
        return False


def load_seen(seen_path):
    if not os.path.exists(seen_path):
        return set()
    with open(seen_path, "r", encoding="utf-8") as f:
        return set(l.strip() for l in f if l.strip())


def mark_seen(seen_path, note_id):
    with open(seen_path, "a", encoding="utf-8") as f:
        f.write(note_id + "\n")


def search_cards(search_target, keyword):
    """在搜索 tab 上导航并提取笔记卡片（带 token 链接）。"""
    q = urllib.parse.quote(keyword)
    navigate(search_target, f"https://www.xiaohongshu.com/search_result?keyword={q}&source=web_explore_feed")
    time.sleep(2.5)
    js = (
        "JSON.stringify(Array.from(document.querySelectorAll('section.note-item')).map(n=>{"
        "const a=n.querySelector('a[href*=\\'search_result\\']');"
        "const t=n.querySelector('.title');"
        "const au=n.querySelector('.author .name');"
        "return a?{href:a.href,title:t?t.innerText.trim():null,author:au?au.innerText.trim():null}:null;"
        "}).filter(Boolean))"
    )
    r = eval_js(search_target, js)
    if r.get("error") or not r.get("value"):
        return []
    try:
        cards = json.loads(r["value"])
    except Exception:
        return []
    return cards


def open_and_extract(url, city, out_prefix):
    """打开笔记，从 __INITIAL_STATE__ 提取结构化数据并下载图片。"""
    t = new_tab(url)
    try:
        time.sleep(4.0)
        js = (
            "JSON.stringify((function(){"
            "var m=window.__INITIAL_STATE__&&window.__INITIAL_STATE__.note&&window.__INITIAL_STATE__.note.noteDetailMap;"
            "if(!m) return null;"
            "var seg=location.pathname.split('/');"
            "var id=seg[2]||'';"
            "var n=m[id]&&m[id].note;"
            "if(!n) return null;"
            "var imgs=[];"
            "(n.imageList||[]).forEach(function(i){if(i&&i.urlDefault)imgs.push(i.urlDefault);});"
            "var tags=[];"
            "(n.tagList||[]).forEach(function(x){tags.push(typeof x==='string'?x:(x.name||x.id||''));});"
            "return {id:id,title:n.title,desc:n.desc,time:n.time,ipLocation:n.ipLocation,type:n.type,"
            "author:n.user&&n.user.nickname,tags:tags,images:imgs};"
            "})())"
        )
        r = eval_js(t, js)
        if r.get("error") or not r.get("value"):
            return None
        note = json.loads(r["value"])
        if not note:
            return None
        note["_city"] = city
        note["_url"] = url
        # 下载图片到 data/images/{city}/{noteId}/ 下
        img_dir = os.path.join(IMAGES, city, note["id"])
        os.makedirs(img_dir, exist_ok=True)
        saved = []
        for i, u in enumerate(note.get("images", [])):
            p = os.path.join(img_dir, f"{i}.webp")
            if download(u, p):
                saved.append(p)
        note["_image_paths"] = saved
        return note
    finally:
        close_tab(t)


def main():
    keywords = json.loads(sys.argv[1]) if len(sys.argv) > 1 else []
    city = sys.argv[2] if len(sys.argv) > 2 else "shanghai"
    max_notes = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    out_file = sys.argv[4] if len(sys.argv) > 4 else f"notes_{city}.jsonl"
    os.makedirs(TABLES, exist_ok=True)
    NOTES_JSONL = os.path.join(TABLES, out_file)
    SEEN_FILE = os.path.join(TABLES, out_file + ".seen")
    seen = load_seen(SEEN_FILE)

    search_target = new_tab("https://www.xiaohongshu.com/explore")
    try:
        collected = 0
        for kw in keywords:
            cards = search_cards(search_target, kw)
            print(f"[search] {kw} -> {len(cards)} cards", flush=True)
            for c in cards:
                if collected >= max_notes:
                    break
                nid = c["href"].split("/search_result/")[1].split("?")[0] if "/search_result/" in c["href"] else None
                if not nid or nid in seen:
                    continue
                try:
                    note = open_and_extract(c["href"], city, out_file)
                except Exception as e:
                    print(f"[err] note {nid}: {repr(e)}", flush=True)
                    continue
                if not note:
                    print(f"[skip] note {nid} no data", flush=True)
                    continue
                mark_seen(SEEN_FILE, nid)
                with open(NOTES_JSONL, "a", encoding="utf-8") as f:
                    f.write(json.dumps(note, ensure_ascii=False) + "\n")
                collected += 1
                print(f"[note] {collected} {note['title'][:40]} imgs={len(note['images'])}", flush=True)
                time.sleep(2.5)
            if collected >= max_notes:
                break
        print(f"DONE collected={collected}", flush=True)
    finally:
        close_tab(search_target)


if __name__ == "__main__":
    main()
