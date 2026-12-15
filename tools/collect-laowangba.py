#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采集「明日之星 / laowangba」的两个公开榜单，写成本地快照。

来源（均为公开接口，不需要登录，不保存账号密码）：
  10W+ 公众号  https://laowangba.com/api/wechat-topics/showcase
  贴图选题     https://laowangba.com/api/card-topics/showcase

AI 新闻不在这里：它由 node 半直连 aihot.news 的 /api/v1/items（见 lib/index.js），
原始时序流更准，也省掉一层二手快照。

为什么不直接把接口返回整份塞给前端：
  · 公众号全量 6.3 MB / 4899 条，贴图 1.7 MB / 1026 条，浏览器首屏解析会卡；
  · 这些站点会改字段、限流，插件只依赖自己的快照结构；
  · 每次打开都请求第三方既慢又不礼貌，所以只给手动「同步」按钮。

用法：
  python3 tools/collect-laowangba.py                 # 两个都采（默认）
  python3 tools/collect-laowangba.py '{"what":"wechat-topics"}'
  python3 tools/collect-laowangba.py '{"what":"card-topics"}'
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib"
BASE = "https://laowangba.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CN = timezone(timedelta(hours=8))

WECHAT_CATEGORIES = {
    "ai": "AI 与效率",
    "career": "职场商业",
    "creator": "自媒体运营",
    "health": "健康养生",
    "beauty": "美妆穿搭",
    "food": "美食菜谱",
    "home": "家居生活",
    "emotion": "情感成长",
}
CARD_PLATFORM = {"xiaohongshu": "小红书", "wechat_mp": "公众号"}


def now_text() -> str:
    return datetime.now(CN).strftime("%Y-%m-%d %H:%M")


def iso_text(value: str | None) -> str:
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone(CN).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(value)[:16].replace("T", " ")


def clip(value, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text[:limit] if len(text) > limit else text


def fetch_json(path: str, params: dict | None = None, timeout: int = 90):
    url = BASE + path
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params)
    last = None
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            last = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"请求失败 {url}: {last}")


def write_snapshot(name: str, payload: dict) -> Path:
    LIB.mkdir(parents=True, exist_ok=True)
    out = LIB / name
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(out)
    return out


def wechat_row(raw: dict) -> dict:
    published = iso_text(raw.get("publishedAt"))
    return {
        "key": "wx:" + str(raw.get("id") or ""),
        "title": clip(raw.get("title"), 160),
        "summary": clip(raw.get("desc"), 220),
        "account": clip(raw.get("account"), 60),
        "readLabel": clip(raw.get("readText"), 30),
        "readCount": int(raw.get("readCount") or 0),
        "like": int(raw.get("likes") or 0),
        "wow": int(raw.get("wow") or 0),
        "share": int(raw.get("shares") or 0),
        "comment": int(raw.get("comments") or 0),
        "publicTime": published,
        "date": published[:10],
        "url": str(raw.get("url") or ""),
        "cover": str(raw.get("cover") or ""),
        "cat": str(raw.get("categoryId") or ""),
        "categoryName": str(raw.get("categoryName") or WECHAT_CATEGORIES.get(raw.get("categoryId"), "")),
        "isDarkhorse": bool(raw.get("isDarkhorse")),
    }


def collect_wechat(per_category: int = 28, darkhorse: int = 6) -> dict:
    data = fetch_json("/api/wechat-topics/showcase", {"category": "all"}, timeout=120)
    raws = data.get("items") or []
    if not raws:
        raise RuntimeError("10W+ 公众号接口没有返回 items")

    buckets: dict[str, list[dict]] = {}
    for raw in raws:
        row = wechat_row(raw)
        row["hot"] = min(row["readCount"], 100001) + row["like"] * 10 + row["wow"] * 8 + row["share"] * 2
        buckets.setdefault(row["cat"], []).append(row)

    picked: list[dict] = []
    for cid in WECHAT_CATEGORIES:
        rows = sorted(buckets.get(cid, []), key=lambda r: (r["hot"], r["publicTime"]), reverse=True)
        chosen = rows[:per_category]
        # 低粉/黑马再补几条：同分类里 isDarkhorse 为真、且还没进 top 的文章
        extra = [r for r in rows if r["isDarkhorse"] and r not in chosen][:darkhorse]
        picked.extend(chosen + extra)

    for idx, row in enumerate(picked):
        row["rank"] = idx + 1
        row["cats"] = [row["categoryName"]] if row["categoryName"] else []

    return {
        "ok": True,
        "source": "laowangba · 10W+ 公众号选题",
        "sourceUrl": "https://laowangba.com/app#/wechat-topics",
        "fetchedAt": now_text(),
        "updatedAt": str(data.get("updatedAt") or ""),
        "allTotal": int(data.get("allTotal") or len(raws)),
        "categories": [{"id": k, "name": v} for k, v in WECHAT_CATEGORIES.items()],
        "counts": {cid: len(buckets.get(cid, [])) for cid in WECHAT_CATEGORIES},
        "items": picked,
        "warnings": [],
    }


def card_row(raw: dict) -> dict:
    published = iso_text(raw.get("publishedAt"))
    images = [str(x) for x in (raw.get("images") or []) if x][:12]
    cover = str(raw.get("cover") or (images[0] if images else ""))
    collects = int(raw.get("collects") or 0)
    likes = int(raw.get("likes") or 0)
    return {
        "key": "card:" + str(raw.get("id") or raw.get("noteId") or ""),
        "title": clip(raw.get("title"), 140),
        "summary": clip(raw.get("desc"), 200),
        "author": clip(raw.get("author"), 60),
        "platform": CARD_PLATFORM.get(raw.get("platform"), str(raw.get("platform") or "")),
        "likes": likes,
        "collects": collects,
        "comments": int(raw.get("comments") or 0),
        "fans": int(raw.get("fans") or 0),
        "collectRatio": raw.get("collectRatio"),
        "imageCount": int(raw.get("imageCount") or len(images) or 1),
        "images": images,
        "cover": cover,
        "publicTime": published,
        "date": published[:10],
        "url": str(raw.get("url") or ""),
        "cat": str(raw.get("categoryId") or ""),
        "categoryName": str(raw.get("categoryName") or WECHAT_CATEGORIES.get(raw.get("categoryId"), "")),
        "isLowFan": bool(raw.get("isLowFan")),
        "isDarkhorse": bool(raw.get("isDarkhorse")),
    }


def collect_cards(per_category: int = 30, low_fan: int = 5) -> dict:
    data = fetch_json("/api/card-topics/showcase", timeout=120)
    raws = data.get("items") or []
    if not raws:
        raise RuntimeError("贴图选题接口没有返回 items")

    buckets: dict[str, list[dict]] = {}
    for raw in raws:
        row = card_row(raw)
        row["hot"] = row["collects"] * 2 + row["likes"] + row["comments"] * 5
        buckets.setdefault(row["cat"], []).append(row)

    picked: list[dict] = []
    for cid in WECHAT_CATEGORIES:
        rows = sorted(buckets.get(cid, []), key=lambda r: (r["hot"], r["publicTime"]), reverse=True)
        chosen = rows[:per_category]
        extra = [r for r in rows if r["isLowFan"] and r not in chosen][:low_fan]
        picked.extend(chosen + extra)

    for idx, row in enumerate(picked):
        row["rank"] = idx + 1
        row["cats"] = [row["categoryName"]] if row["categoryName"] else []

    return {
        "ok": True,
        "source": "laowangba · 贴图选题",
        "sourceUrl": "https://laowangba.com/app#/card-topics",
        "fetchedAt": now_text(),
        "updatedAt": str(data.get("updatedAt") or ""),
        "allTotal": int(data.get("allTotal") or len(raws)),
        "categories": [{"id": k, "name": v} for k, v in WECHAT_CATEGORIES.items()],
        "counts": {cid: len(buckets.get(cid, [])) for cid in WECHAT_CATEGORIES},
        "items": picked,
        "warnings": [],
    }


def main() -> int:
    payload = {}
    if len(sys.argv) > 1 and sys.argv[1].strip():
        try:
            payload = json.loads(sys.argv[1])
        except json.JSONDecodeError:
            print("参数必须是 JSON，例如 {\"what\":\"wechat-topics\"}", file=sys.stderr)
            return 2
    what = str(payload.get("what") or "all")
    jobs = {
        "wechat-topics": ("wechat-topics.snapshot.json", collect_wechat),
        "card-topics": ("card-topics.snapshot.json", collect_cards),
    }
    targets = list(jobs) if what == "all" else [what]
    if any(t not in jobs for t in targets):
        print(f"未知数据源：{what}", file=sys.stderr)
        return 2

    failed = 0
    for name in targets:
        filename, fn = jobs[name]
        try:
            snap = fn()
            out = write_snapshot(filename, snap)
            print(f"OK {name} -> {out.name} · {len(snap.get('items') or []) or sum(len(v) for v in (snap.get('modes') or {}).values())} 条")
        except Exception as exc:
            failed += 1
            print(f"FAIL {name}: {exc}", file=sys.stderr)
    return 1 if failed == len(targets) else 0


if __name__ == "__main__":
    raise SystemExit(main())
