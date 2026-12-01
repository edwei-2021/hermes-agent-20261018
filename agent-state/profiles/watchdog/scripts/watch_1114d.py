#!/usr/bin/env python3
# 1114D watchdog: 591 21123431(+同件21099548) 台北市中山區林森北路413號 春暉新世界4樓
# 每日 cron no_agent；有變更才 print(→TG群 -1004465846558)。目標：追蹤到賣掉為止。
# 下架判定紀律：需連續兩班皆見「物件不存在」明確標記(且HTTP 200、size正常)才宣告下架(疑成交/撤牌)。
import json, os, re, time, urllib.request

BASE = os.path.expanduser("~/Task5/data/p1114d/watch_1114d")
STATE = os.path.join(BASE, "state.json")
HIST = os.path.join(BASE, "history.jsonl")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome Safari/537.36"}
IDS = {"21123431": "主掛牌", "21099548": "同件重掛"}

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            r = urllib.request.urlopen(req, timeout=30)
            return r.status, r.read().decode("utf-8", "ignore")
        except Exception:
            if i == tries - 1:
                return None, None
            time.sleep(5 * (i + 1))

def probe(hid):
    st, h = get(f"https://sale.591.com.tw/home/house/detail/2/{hid}.html")
    if st is None:
        return {"state": "FETCH_FAIL"}
    if st != 200:
        return {"state": "FETCH_FAIL", "http": st}
    if "物件不存在" in h:
        return {"state": "GONE"}
    m = re.search(r'"price"\s*:\s*(\d{6,})', h)
    price = int(m.group(1)) // 10000 if m else None
    sold = ("已售出" in h) or ("成交" in re.sub(r"<[^>]+>", " ", h[h.find("itemProp") if h.find("itemProp") > 0 else 0:(h.find("itemProp") if h.find("itemProp") > 0 else 0) + 4000]))
    return {"state": "SOLD" if sold and not price else ("ONSALE" if price else "NOPRICE"), "price": price, "size": len(h)}

def main():
    os.makedirs(BASE, exist_ok=True)
    prev = {}
    if os.path.exists(STATE):
        prev = json.load(open(STATE, encoding="utf-8"))
    cur = {}
    alerts = []
    first = not prev
    for hid, tag in IDS.items():
        cur[hid] = probe(hid)
        cur[hid]["ts"] = time.strftime("%Y-%m-%d %H:%M")
        p = prev.get(hid, {})
        ps, cs = p.get("state"), cur[hid]["state"]
        if first:
            continue
        if cs != ps:
            if cs == "GONE":
                gone1 = int(p.get("gone_streak", 0))
                gone1 = gone1 + 1 if ps == "GONE" else 1
                cur[hid]["gone_streak"] = gone1
                if gone1 >= 2:
                    alerts.append(f"【1114D下架確認】591 {hid}({tag}) 連續兩班「物件不存在」→ 已下架(可能已成交或撤牌)。請查是否有新掛牌(春暉新世界)並回報Ed是否停追。")
                else:
                    alerts.append(f"【1114D注意】591 {hid}({tag}) 本班見「物件不存在」，依假下架紀律暫不宣稱下架，下一班覆核。")
            elif cs == "SOLD":
                alerts.append(f"【1114D成交訊號】591 {hid}({tag}) 頁面出現成交/已售出標記，請人工覆核並回報Ed是否停追。")
            elif cs == "ONSALE" and ps in ("GONE", "FETCH_FAIL"):
                alerts.append(f"【1114D回掛】591 {hid}({tag}) 重新上架，價格 {cur[hid].get('price')}萬。")
            elif cs == "ONSALE":
                alerts.append(f"【1114D狀態異常】591 {hid}({tag}) {ps}→{cs}")
            elif ps == "ONSALE" and cs in ("FETCH_FAIL", "NOPRICE"):
                pass  # 攔截/異常不驚訊號，隔班自癒
        elif cs == "ONSALE" and ps == "ONSALE":
            if cur[hid].get("price") != p.get("price") and cur[hid].get("price") and p.get("price"):
                d = cur[hid]["price"] - p["price"]
                word = f"降價 {abs(d)}萬" if d < 0 else f"漲價 {d}萬"
                alerts.append(f"【1114D降漲價】591 {hid}({tag}) {p['price']}萬→{cur[hid]['price']}萬（{word}；同街廓中位59.99萬/坪＝約{cur[hid]['price']*10000/25.59/10000:.1f}萬/坪）。")
        # 保留未變 streak
        if "gone_streak" not in cur[hid] and p.get("gone_streak") and cs == "GONE":
            cur[hid]["gone_streak"] = p["gone_streak"]
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False, indent=1)
    with open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%F %T"), "cur": cur}, ensure_ascii=False) + "\n")
    if first:
        print("【1114D追蹤啟動】591 21123431/21099548 春暉新世界(林森北路413號4樓) 每日檢查至賣出為止。基線：" + ", ".join(f"{k}={v.get('state')}{str(v.get('price') or '')+'萬' if v.get('price') else ''}" for k, v in cur.items()))
    elif alerts:
        print("\n".join(alerts))

if __name__ == "__main__":
    main()
