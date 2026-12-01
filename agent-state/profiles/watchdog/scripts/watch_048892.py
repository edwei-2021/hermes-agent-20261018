#!/usr/bin/env python3
# 1108B watchdog: 北院115司執048892 中正區新生南路一段140巷9號1樓
# 每日兩班(12:30/19:30) 由 Hermes cron no_agent 執行；有狀態變更才 print(→TG群)。
import json, os, re, sys, time, urllib.request

BASE = os.path.expanduser("~/TaskTaipei/data/watch_048892")
STATE = os.path.join(BASE, "state.json")
HIST = os.path.join(BASE, "history.jsonl")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}

UHOMES = "https://uhomes.com.tw/foreclosure/detail/14769"
TREELAZY = "https://treelazy.com/real-estate/taipei/zhongzheng"
OFFICIAL = "https://aomp109.judicial.gov.tw/tw/cp-1059-1381-1.html"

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

def parse_treelazy():
    h = get(TREELAZY)
    if not h:
        return None
    for row in re.split(r"<tr", h):
        if "新生南路一段140巷9號1樓" in row:
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row))
            st = re.search(r"(待拍|拍定|流標|停拍|撤銷|債權人承受)", t)
            pr = re.search(r"([\d,]+)萬", t)
            dt = re.search(r"(11\d/\d\d/\d\d)", t)
            rp = re.search(r"第\s*(\d)\s*拍", t)
            return {"src": "treelazy", "status": st.group(1) if st else None,
                    "round": (rp.group(1) + "拍") if rp else None,
                    "bid_date": dt.group(1) if dt else None,
                    "price": (pr.group(1) + "萬") if pr else None}
    return None

def main():
    os.makedirs(BASE, exist_ok=True)
    recs = [r for r in (parse_uhomes(), parse_treelazy()) if r]
    if not recs:
        print("[1108B] 全部來源抓取失敗（北院115司執048892 新生南路一段140巷9號1樓）— 本班未比對，請留意。")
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
            print("[1108B] 基線已建立：" + "｜".join(f"{k}={cur.get(k)}" for k in fields) + "（此為快照，非變更）")
        return
    chg = [k for k in fields if cur.get(k) and prev.get("cur", {}).get(k) != cur.get(k)]
    if chg or verbose:
        old = prev.get("cur", {})
        lines = ["[1108B] 法拍狀態變更｜北院115司執048892｜中正區新生南路一段140巷9號1樓（27.47坪1樓公寓・點交）"]
        for k in chg:
            lines.append(f"・{k}: {old.get(k)} → {cur.get(k)}")
        if not chg and verbose:
            lines = ["[1108B] 現況快照｜北院115司執048892"]
            lines.append("・" + "｜".join(f"{k}={cur.get(k)}" for k in fields))
        for r in recs:
            lines.append(f"（來源 {r['src']}：{r.get('status')} {r.get('round')} {r.get('bid_date')} {r.get('price')}）")
        lines.append("官方公告覆核：" + OFFICIAL)
        lines.append("uhomes：" + UHOMES)
        if cur.get("status") in ("拍定", "債權人承受"):
            lines.append("⚠ 已結束案件，請確認是否停止 1108B 追蹤。")
        print("\n".join(lines))

if __name__ == "__main__":
    main()
