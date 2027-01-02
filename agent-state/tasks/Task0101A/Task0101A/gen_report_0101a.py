# 任務0101A 報告產生器：成功大學周邊 2km 低總價（公寓≤1050萬 / 透天≤800萬）
# 輸出 REPORT-0101A.md：主軸（校準通過＋口徑閘）＋待查證清單（分原因）＋口徑與方法實名
import json, csv
from pathlib import Path
from datetime import datetime
from collections import Counter

TASK = Path.home() / "Task0101A"
import os
_r = TASK / os.environ.get("R0101_ROWS", "final_rows.json")
_p = TASK / os.environ.get("R0101_PENDING", "pending.json")
_j = TASK / os.environ.get("R0101_REJECTED", "rejected.json")
rows = json.load(open(_r, encoding="utf-8"))
pending = json.load(open(_p, encoding="utf-8"))
rejected = json.load(open(_j, encoding="utf-8"))
now = datetime.now().strftime("%Y-%m-%d %H:%M")

def wan(v): return f"{v:,.0f}" if v else "—"

hdr = ["掛牌代碼", "形態", "樓層", "地址", "里", "總價(萬)", "坪", "單價(萬/坪)",
       "屋齡", "距離(m)", "定位方法", "校正", "連結"]
def line(r):
    pk = r["pk"]
    url = r["url"]
    anchor = pk if not pk.isdigit() else url.split("/")[-1].split(".")[0]
    link = f"[{anchor}]({url})"
    return [pk, r["form"], r.get("floor") or "—", r["addr"], "—",
            wan(r["price_wan"]), f"{r['ping']:.1f}" if r.get("ping") else "—",
            wan(r["uprice_wan_ping"]) if r.get("uprice_wan_ping") else "—",
            f"{r['houseage']:.0f}" if r.get("houseage") else "—",
            r["dist_m"], r["loc_method"], r["geo_verify"], link]

md = []
md.append(f"# 0101A 成功大學周邊（2km）低總價掛牌報告")
md.append(f"\n產生：{now}｜中心 22.998962713851007,120.21717083573968（Ed 01-01 指定）｜半徑 2,000m")
md.append("\n## 口徑（沿用 1231A，Ed 定案）")
md.append("- 公寓：本楼層≦4F 且 總樓層≦5F、標題無電梯字样、總價≦900萬（Ed 01-02 修正口徑）")
md.append("- 透天：標題含透天 或 列表『整棟/整層』、總價≦1,100萬（Ed 01-02 修正口徑）")
md.append("- 座標鐵則（Ed 01-01）：只收【門牌精準／巷相鄰插值／詳情geo對門牌帶≤150m 校正通過】三軌；估算座標一律不入主軸，進待查證")
md.append("- 來源：591＋信義房屋（台南全市 855 頁 01-01 重掃）；信義件以掛牌代碼（含字母）辨識，定位＝信義自帶pin 過同款門牌帶/OSM路型校正（巷50m/路150m/路型30m，與591同容差）")
md.append(f"\n## 主軸入列：{len(rows)} 件（公寓 {sum(1 for r in rows if r['form']=='公寓')}／透天 {sum(1 for r in rows if r['form']=='透天')}）")
ap = [r for r in rows if r["form"] == "公寓"]
tt = [r for r in rows if r["form"] == "透天"]
for name, grp in (("公寓", ap), ("透天", tt)):
    if not grp: continue
    md.append(f"\n### {name}（{len(grp)} 件，依距離排序）\n")
    md.append("| " + " | ".join(hdr) + " |")
    md.append("|" + "---|"*len(hdr))
    for r in grp:
        md.append("| " + " | ".join(map(str, line(r))) + " |")
    ps = [r["price_wan"] for r in grp if r["price_wan"]]
    us = [r["uprice_wan_ping"] for r in grp if r.get("uprice_wan_ping")]
    if ps:
        md.append(f"\n{name}統計：總價 {min(ps):,.0f}~{max(ps):,.0f} 萬（中位 {sorted(ps)[len(ps)//2]:,.0f}）"
                  + (f"；單價中位 {sorted(us)[len(us)//2]:.1f} 萬/坪" if us else ""))

# 待查證
reason_c = Counter((x.get("reason") or x.get("why") or "?") for x in pending)
md.append(f"\n## 待查證／未抓：{len(pending)} 件")
md.append("\n| 原因 | 件數 |")
md.append("|---|---|")
for k, v in reason_c.most_common():
    md.append(f"| {k} | {v} |")
md.append("\n> 『詳情404』＝591 列表仍在但詳情頁已 404（詳情層已下架，入下架列）；『門牌帶外』＝詳情 pin 離該路/巷實測門牌帶>150m（591 業者 pin 不可信，Ed 鐵則拦除）；『無校準源』＝該路段門牌庫無點，非座標錯。01-02 詳情已全數抓取，無『詳情未抓』遺漏。")

md.append(f"\n## 口徑排除：{len(rejected)} 件")
rc = Counter()
for x in rejected:
    rs = x["reason"]
    key = ("距離>2km" if "距離" in rs else "電梯" if rs == "電梯"
           else "形態超口徑(華廈/大樓層)" if "形態" in rs else "總價超閘")
    rc[key] += 1
md.append("\n| 原因 | 件數 |")
md.append("|---|---|")
for k, v in rc.most_common():
    md.append(f"| {k} | {v} |")

md.append("\n## 資料來源與方法")
md.append("- 列表池：591 雙源快照（t03_591phone.db，12-31 手機軌＋本機掃）台南市全部在售 → 預篩門牌庫 3km")
md.append("- 詳情：egressd 配額軌抓取（raw 全存 D 碟＋payload 直通，Ed 雙存鐵則）；總價/坪數以詳情 ld+json 為準")
md.append("- 門牌校正：台南市政府門牌電子地圖全量（tn_doorplate）；巷簇/路簇兩階")
md.append("- 591 詳情頁為 SPA 殼：型態/樓層判定用列表 payload floor 欄（1231A 同法）")

(TASK/"REPORT-0101A.md").write_text("\n".join(md), encoding="utf-8")
# CSV 附檔
with open(TASK/"final_rows.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr)
    for r in rows: w.writerow(line(r))
print(f"REPORT-0101A.md 完成：主軸 {len(rows)}（公寓 {len(ap)}/透天 {len(tt)}）、待查證 {len(pending)}、排除 {len(rejected)}")
