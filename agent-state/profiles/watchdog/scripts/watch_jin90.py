#!/usr/bin/env python3
# 1108C watchdog: 北金職二字第90號 中山區民權東路二段135巷20弄4號1樓（行政執行署金拍）
# 每日兩班(12:30/19:30) 由 Hermes cron no_agent 執行；有狀態變更才 print(→TG群)。
import json, os, re, sys, time, urllib.request

BASE = os.path.expanduser("~/TaskTaipei/data/watch_jin90")
STATE = os.path.join(BASE, "state.json")
HIST = os.path.join(BASE, "history.jsonl")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}

UHOMES = "https://uhomes.com.tw/foreclosure/detail/14740"
HOUSEINFO = "https://www.house-info.com.tw/FHouse/%E4%B8%AD%E5%B1%B1%E5%8D%80%E6%B3%95%E6%8B%8D%E5%B1%8B.htm"
OFFICIAL = "https://www.tpkonsale.moj.gov.tw/"  # 法務部行政執行署拍賣公告查詢系統

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "ignore")
        except Exception:
            if i == tries - 1:
                return None
            time.sleep(4 * (i + 1))

def norm(html):
    html = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html)
    html = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html)

def parse_uhomes():
    h = get(UHOMES)
    if not h:
        return None
    t = norm(h)
    def grab(pat):
        m = re.search(pat, t)
        return m.group(1).strip().replace("，", "") if m else None
    return {
        "src": "uhomes",
        "status": grab(r"開\s*標\s*結\s*果\s*([^\s]+)"),
        "round": grab(r"拍\s*次\s*(\d+拍)"),
        "bid_date": grab(r"開\s*標\s*日\s*([\d/]+)"),
        "price": grab(r"公\s*告\s*底\s*價\s*([\d,.]+萬)"),
    }

def parse_houseinfo():
    # 透明房訊列表頁，逐頁掃（至多4頁）找本地址；狀態欄有限，只取到價作為旁證
    for p in ("", "?no=2", "?no=3", "?no=4"):
        h = get(HOUSEINFO + p)
        if not h:
            continue
        for row in re.split(r"<tr|###", norm(h)):
            if "民權東路二段135巷20弄4號1樓" in row:
                pr = re.findall(r"售([\d,]+萬[\d,]*)", row)
                return {"src": "house-info", "status": None, "round": None,
                        "bid_date": None, "price": pr[0] if pr else None}
    return None

def main():
    os.makedirs(BASE, exist_ok=True)
    recs = [r for r in (parse_uhomes(), parse_houseinfo()) if r]
    if not recs:
        print("[1108C] 全部來源抓取失敗（北金職二90 民權東路二段135巷20弄4號1樓）— 本班未比對，請留意。")
        return
    cur = next((r for r in recs if r["src"] == "uhomes"), recs[0])
    fields = ("status", "round", "bid_date", "price")
    prev = None
    if os.path.exists(STATE):
        prev = json.load(open(STATE, encoding="utf-8"))
    json.dump({"ts": time.strftime("%F %T"), "cur": cur, "all": recs},
              open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(HIST, "a", encoding="utf-8").write(
        json.dumps({"ts": time.strftime("%F %T"), "cur": cur}, ensure_ascii=False) + "\n")
    verbose = "--verbose" in sys.argv
    if prev is None:
        if verbose:
            print("[1108C] 基線已建立：" + "｜".join(f"{k}={cur.get(k)}" for k in fields) + "（此為快照，非變更）")
        return
    chg = [k for k in fields if cur.get(k) and prev.get("cur", {}).get(k) != cur.get(k)]
    if chg or verbose:
        old = prev.get("cur", {})
        lines = ["[1108C] 金拍狀態變更｜115北金職二字第90號｜中山區民權東路二段135巷20弄4號1樓（30.38坪1樓公寓・不點交・有增建）"]
        for k in chg:
            lines.append(f"・{k}: {old.get(k)} → {cur.get(k)}")
        if not chg and verbose:
            lines = ["[1108C] 現況快照｜115北金職二字第90號"]
            lines.append("・" + "｜".join(f"{k}={cur.get(k)}" for k in fields))
        for r in recs:
            lines.append(f"（來源 {r['src']}：{r.get('status')} {r.get('round')} {r.get('bid_date')} {r.get('price')}）")
        lines.append("官方（執行署拍賣公告）：" + OFFICIAL)
        lines.append("uhomes：" + UHOMES)
        if cur.get("status") in ("拍定", "債權人承受"):
            lines.append("⚠ 已結束案件，請確認是否停止 1108C 追蹤。")
        print("\n".join(lines))

if __name__ == "__main__":
    main()
