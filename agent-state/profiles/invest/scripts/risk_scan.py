#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高風險事件掃描器：盯 watchlist.json 的股票新聞，只在新出現的高風險事件時輸出告警。
資料源: Google News RSS (en/zh) + 鉅亨網搜尋 API (zh 加碼)。
去重: risk_seen.json 記錄已看過的標題；首次用 --baseline 建基準不告警。
排程: Hermes cron no_agent 直送 stdout（無告警時無輸出=不打擾）。
"""
import json, os, re, sys, subprocess, datetime, urllib.parse, xml.etree.ElementTree as ET

BASE = os.path.expanduser("~/.hermes/profiles/invest")
WATCH = os.path.join(BASE, "watchlist.json")
SEEN = os.path.join(BASE, "macro", "risk_seen.json")
UA = "Mozilla/5.0"

# 高風險規則（可檢核：命中字根即告警，字根列表即規則來源）
EN_HIGH = re.compile(
    r"securities (?:class action|lawsuit|investigation)|class action|lawsuit|\bsued\b|\bsues\b|\bis sued|"
    r"investigat\w+ .{0,40}(?:securities|shareholder|investor)|notifies investors|"
    r"(?:sec|regulator).{0,30}(?:charge|subpoena)|fraud|accounting (?:irregularit|restat)|"
    r"restat\w+ .{0,20}(?:revenue|financial)|going concern|bankruptc|chapter 11|"
    r"delist\w*|trading halt|withdraw\w* (?:its |the )?(?:full[- ]year |fy )?guidance|"
    r"cut\w* (?:its |the )?guidance|guidance.{0,20}(?:withdraw|cut|lower|suspend)|"
    r"insider.{0,20}(?:sold|dumped)|sec\. filings? .{0,30}sold", re.I)
ZH_HIGH = re.compile(
    r"集體訴訟|提起訴訟|訴訟|起訴|約談|搜索|押解|羈|違反證券交易法|違反.{0,8}(?:證券|營業秘密)|"
    r"證券管理|富貴|下市|終止上市|終止上櫃|停止買賣|暫停轉讓|全額買回|破產|解散|"
    r"撤回(?:全年|當季|本年度)?財測|財測.{0,6}撤回|不給財測|會計.{0,6}(?:不實|重述)|"
    r"重大異?常(?:情形)?報載|内线交易|內線交易", re.I)

def curl(url, timeout=25):
    try:
        r = subprocess.run(["curl", "-sS", "--doh-url", "https://1.1.1.1/dns-query",
                            "-m", str(timeout), "-A", UA, url],
                           capture_output=True, text=True, timeout=timeout + 10)
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""

def gnews(query, lang):
    q = urllib.parse.quote(query)
    if lang == "zh":
        url = ("https://news.google.com/rss/search?q=%s+when:2d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant" % q)
        pat = ZH_HIGH
    else:
        url = ("https://news.google.com/rss/search?q=%s+when:2d&hl=en-US&gl=US&ceid=US:en" % q)
        pat = EN_HIGH
    raw = curl(url)
    items = []
    if not raw:
        return items
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return items
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        src = it.find("{*}source")
        sname = src.text.strip() if src is not None and src.text else ""
        if title and pat.search(title):
            items.append({"title": title, "link": link, "pub": pub, "src": sname})
    return items

def cnyes(name):
    today = datetime.date.today()
    start = (today - datetime.timedelta(days=5))
    fmt = lambda d: "%d-%d-%d" % (d.year, d.month, d.day)
    url = ("https://api.cnyes.com/media/api/v2/searchAllMatch?q=%s&page=1&startAt=%s&endAt=%s"
           % (urllib.parse.quote(name), fmt(start), fmt(today)))
    try:
        d = json.loads(curl(url) or "{}")
    except json.JSONDecodeError:
        return []
    out = []
    items = d.get("items") or {}
    raw_items = items.get("data") if isinstance(items, dict) else items
    for it in (raw_items or []):
        f = it.get("fields", it) if isinstance(it, dict) else {}
        title = f.get("title") or f.get("description") or ""
        nid = f.get("news_id") or f.get("_id") or ""
        link = "https://news.cnyes.com/news/id/%s" % nid if nid else ""
        pub = str(f.get("published", ""))
        if title and ZH_HIGH.search(title):
            out.append({"title": title, "link": link, "pub": pub, "src": "鉅亨網"})
    return out

def main():
    baseline = "--baseline" in sys.argv
    watch = json.load(open(WATCH, encoding="utf-8"))
    seen = set(json.load(open(SEEN, encoding="utf-8"))) if os.path.exists(SEEN) else set()
    alerts, new_keys = [], []
    for w in watch:
        sym, name, lang = w["symbol"], w.get("name", w["symbol"]), w.get("lang", "en")
        hits = gnews('%s OR "%s"' % (sym, name) if lang == "en" else name, lang)
        if lang == "zh":
            hits += gnews(sym, "zh") + cnyes(name)
        for h in hits:
            key = "%s|%s" % (sym, re.sub(r"\s+| - .*$", "", h["title"])[:80])
            new_keys.append(key)
            if key not in seen and not baseline:
                alerts.append("[%s] %s\n  %s｜%s\n  %s" % (sym, h["title"], h.get("src", ""), h.get("pub", "")[:22], h.get("link", "")))
    seen.update(new_keys)
    os.makedirs(os.path.dirname(SEEN), exist_ok=True)
    json.dump(sorted(seen)[-5000:], open(SEEN, "w", encoding="utf-8"), ensure_ascii=False)
    if baseline:
        sys.stderr.write("baseline: %d 筆已記錄，不告警\n" % len(new_keys))
        return
    if alerts:
        uniq = []
        for a in alerts:
            if a not in uniq:
                uniq.append(a)
        print("🚨 高風險事件告警 %s（規則:scripts/risk_scan.py 字根比對，非判斷）" %
              datetime.datetime.now().strftime("%m/%d %H:%M"))
        print("\n" + "\n—\n".join(uniq))

if __name__ == "__main__":
    main()
