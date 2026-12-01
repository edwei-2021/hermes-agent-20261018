#!/usr/bin/env python3
"""鉅亨網 (Cnyes) 新聞搜尋 — 唯讀、免 key。
用法:
  cnyes_search.py "關鍵字" [--days 90] [--page 1] [--limit 20]
  cnyes_search.py --list            # 今日重要新聞
"""
import argparse, datetime, json, subprocess, sys, urllib.parse, urllib.request

API = "https://api.cnyes.com/media/api/v2/searchAllMatch"
LIST = "https://api.cnyes.com/media/api/v1/newslist/24h"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"


def fetch(url):
    """urllib 先試；DNS/連線失敗時退回 curl + DNS-over-HTTPS。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        try:
            out = subprocess.run(
                ["curl", "-sS", "-m", "25", "--doh-url", "https://1.1.1.1/dns-query",
                 "-A", UA, url],
                capture_output=True, text=True, timeout=40,
            )
            if out.returncode == 0 and out.stdout.strip():
                return json.loads(out.stdout)
            raise RuntimeError(f"curl fallback failed: {out.stderr.strip()[:200]}") from e
        except json.JSONDecodeError:
            raise RuntimeError(f"non-JSON response for {url}") from e


def fmt_pub(ts):
    if not ts:
        return None
    tz = datetime.timezone(datetime.timedelta(hours=8))
    return datetime.datetime.fromtimestamp(int(ts), tz).isoformat(sep=" ", timespec="minutes")


def to_row(r):
    return {
        "news_id": r.get("newsId"),
        "title": r.get("title"),
        "url": f"https://news.cnyes.com/news/id/{r.get('newsId')}",
        "published": fmt_pub(r.get("publishAt")),
        "keywords": r.get("keyword") or [],
        "payment": r.get("payment", 0),
        "excerpt": (r.get("content") or "")[:160],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="?", help="搜尋關鍵字（正體中文命中率最高）")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--page", type=int, default=1)
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--list", action="store_true", help="今日重要新聞，不搜尋")
    a = ap.parse_args()

    if a.list:
        d = fetch(f"{LIST}?limit={a.limit}")
        rows = [to_row(r) for r in d["items"]["data"][: a.limit]]
        print(json.dumps({"mode": "list", "count": len(rows), "items": rows}, ensure_ascii=False, indent=2))
        return

    if not a.query:
        ap.error("需要 query 或 --list")

    today = datetime.date.today()
    start = today - datetime.timedelta(days=a.days)
    # 站方格式 M-D-YYYY（不補零）
    sd = f"{start.year}-{start.month}-{start.day}"
    ed = f"{today.year}-{today.month}-{today.day}"
    url = API + "?" + urllib.parse.urlencode(
        {"q": a.query, "page": a.page, "startAt": sd, "endAt": ed})
    d = fetch(url)
    items = d.get("items", {})
    rows = [to_row(r) for r in items.get("data", [])[: a.limit]]
    meta = {"mode": "search", "query": a.query, "range": [sd, ed],
            "total": items.get("total"), "page": items.get("current_page"),
            "last_page": items.get("last_page"), "count": len(rows)}
    print(json.dumps({**meta, "items": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
