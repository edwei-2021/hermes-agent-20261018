#!/usr/bin/env python3
# 任務1231A 正式報告生成器——格式正典＝任務1127A txt（Ed 兩度指正自創格式，01-02 起禁止偏離）
# 樣板要素：標題三行｜【與上期比較】逐件｜═══ 節 ═══｜一、二、小節(N件)｜每件一行「總價｜坪｜每坪｜樓｜屋齡｜距中心｜地址｜URL」
import json, csv, os
from pathlib import Path
from datetime import date

T = Path.home() / "Task0101A"
TODAY = date.today().isoformat()
CLAT, CLON = 22.998963, 120.217171
PREV_CSV = T / "0101A_銷售主軸_20270101.csv"

rows = json.load(open(T / "final_rows_all.json", encoding="utf-8"))
pend = json.load(open(T / "pending_all.json", encoding="utf-8"))

def fmt(v, suf=""):
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return (f"{v}{suf}" if v not in (None, "", "—", 0) else "?")

def is_sin(r):
    return "信義" in (r.get("src") or "")

def line(r):
    addr = (r.get("addr") or "")
    return (f"  {fmt(r.get('price_wan'),'萬')}｜{fmt(r.get('ping'),'坪')}｜"
            f"{fmt(r.get('uprice_wan_ping'),'萬/坪')}｜{fmt(r.get('floor'))}｜"
            f"{fmt(r.get('houseage'))}｜距中心{fmt(r.get('dist_m'),'m')}｜{addr}｜{r.get('url','')}")

# 上期比較（上期＝01-01 報告 118 件，591 單軌）
prev = {}
if PREV_CSV.exists():
    for r in csv.DictReader(open(PREV_CSV, encoding="utf-8-sig")):
        prev[str(r["掛牌代碼"]).strip()] = (r["形態"], r["地址"], r["總價(萬)"])
cur_pk = {str(r["pk"]) for r in rows if not is_sin(r)}
cur_pk |= {str(x["pk"]) for x in pend if "信義" not in (x.get("src") or "")}
add_list, gone_list, chg_list, demote_list = [], [], [], []
pend_pk = {str(x["pk"]) for x in pend}
sin_new = 0
for r in rows:
    pk = str(r["pk"])
    if is_sin(r):
        sin_new += 1
    elif pk not in prev:
        add_list.append(f"  新增：591售:{pk} {(r.get('addr') or '')[:18]} {fmt(r.get('price_wan'))}")
for pk, (form, addr, p0) in prev.items():
    if pk in cur_pk:
        now = next((r for r in rows if not is_sin(r) and str(r["pk"]) == pk), None)
        if now and now.get("price_wan") and str(int(now["price_wan"])) != str(p0).replace(".0",""):
            chg_list.append(f"  調價：591售:{pk} {addr[:16]} 前價 {p0} → {int(now['price_wan'])}")
    else:
        if pk in pend_pk:
            demote_list.append(f"  降入待查證：591售:{pk} {addr[:16]} 前價 {p0}（本期坐標/口徑待人工複核）")
        else:
            gone_list.append(f"  下架/範圍外（含坐標校正）：591售:{pk} {addr[:16]} 前價 {p0}")

out = []
out.append(f"任務1231A 台南成大核心3公里｜低總價銷售（公寓≤900萬・透天≤1100萬・排除一樓/頂樓加蓋）｜{TODAY}")
out.append(f"中心：成功大學成功校區（22.998963,120.217171）半徑3公里；口徑正典＝KOUJING-0101A.md（公寓≦900萬／透天≦1100萬；一樓排除；確定在售）")
out.append("來源：591房屋交易／信義房屋（雙軌，Ed 11-19 規則；本期信義首度全量）")
out.append("")
out.append("【與上期比較】（上期＝01-01 報告 118 件，591 單軌）")
out.append(f"本期主軸 {len(rows)} 件（591 {sum(1 for r in rows if not is_sin(r))}＋信義 {sin_new}，信義為首度全量掃描）；"
           f"591新增 {len(add_list)} 件；調價 {len(chg_list)} 件；降入待查證 {len(demote_list)} 件；下架/超口徑 {len(gone_list)} 件")
out += add_list + chg_list + demote_list + gone_list
out.append("")

def section(title, form_cn):
    out.append(f"═══ {title} ═══")
    out.append("")
    for src_name, pref in (("591房屋交易", False), ("信義房屋", True)):
        sub = [r for r in rows if (is_sin(r) == pref) and r["form"] == form_cn]
        sub.sort(key=lambda r: (r.get("dist_m") is None, r.get("dist_m") or 9e9))
        out.append(f"{'一' if not pref else '二'}、{src_name}（{len(sub)} 件）（依距中心排序）")
        for r in sub:
            out.append(line(r))
        out.append("")

section("第一節 公寓・正在銷售（3公里內）", "公寓")
section("第二節 透天厝・正在銷售（3公里內）", "透天")

out.append("═══ 第三節 待查證（坐標或口徑未確定，未列入主軸）═══")
out.append("")
for src_name, pref in (("591", False), ("信義", True)):
    sub = [r for r in pend if (("信義" in (r.get("src") or "")) == pref)]
    out.append(f"{'三' if not pref else '四'}、{src_name}（{len(sub)} 件）")
    for r in sub:
        why = r.get("reason") or "坐標經路型/門牌帶校正後距離不確定或超出3km臨界"
        out.append(f"  {r['pk']}｜{(r.get('addr') or '')[:26]}｜距約{fmt(r.get('pre_dist_m'),'m')}｜{why}｜{r.get('url','')}")
    out.append("")

# —— 第四節 口徑外候補（Ed 4910 令：不扔，全量列出＋標已滿足維度）＝ finalize buckets.json d節
try:
    bk = json.load(open(T / "buckets.json", encoding="utf-8"))
except FileNotFoundError:
    bk = {}
D_rows = bk.get("d口徑外候補", [])
G_rows = bk.get("gone下架", [])

def d_group(w):
    if "電梯" in w: return "電梯（非公寓定義）"
    if w.startswith("形態"): return "形態非公寓/透天（詳情判定）"
    if "總價" in w: return "總價超口徑"
    if "校準距離" in w: return "校正後距離>3km"
    return "其他"

out.append("═══ 第四節 口徑外候補（詳情判定不符口徑，全量列出备查；【✓】=該維度已滿足）═══")
out.append("")
groups = {}
for r in D_rows:
    groups.setdefault(d_group(r.get("why", "")), []).append(r)
out.append(f"總計 {len(D_rows)} 件：" + "；".join(f"{g} {len(v)}件" for g, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))))
for g, v in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    out.append(f"—— {g}（{len(v)} 件）——")
    for r in sorted(v, key=lambda x: (x.get("dist_sort") or 9e9)):
        met = "【✓距離】" if r.get("dist_met") else ""
        met += "【✓金額】" if r.get("price_met") else ""
        out.append(f"  {r['pk']}｜{(r.get('addr') or '')[:26]}｜{fmt(r.get('price_wan'),'萬')}｜{r.get('why','口徑外')}{met}｜{r.get('url','')}")
    out.append("")

out.append(f"═══ 第五節 已下架結案（{len(G_rows)} 件，詳情 404／在售狀態消失）═══")
for r in G_rows:
    out.append(f"  {r['pk']}｜{(r.get('addr') or r.get('title') or '')[:26]}｜{r.get('url','')}")
out.append("")

# 附錄統計
c_src = {}
for r in rows:
    k = r["src"]
    c_src[k] = c_src.get(k, 0) + 1
out.append("═══ 附錄 ═══")
out.append("")
out.append(f"主軸組成：{c_src}")
out.append(f"待查證：{len(pend)} 件（坐標校正不確定／3km 臨界；全數列於第三節供人工複核）")
out.append("抓取方法：591 列表全量 664 頁＋台南全量詳情；信義列表全量 15,375 件＋範圍內詳情全抓（雙軌皆 0 缺口收口）")
out.append("坐標方法：巷/巷號走 Overpass address 精確點→OSM 道路最近點校正→路帶 fallback；誤差欄位 loc_acc_m 逐件標註")
out.append(f"生成：{TODAY} report_1127a_0102.py（格式樣板＝任務1127A 2026-12-16 定稿版）")

fn = T / f"任務1231A-台南成大核心3公里-低總價銷售-公寓900透天1100萬-雙軌-{TODAY}.txt"
fn.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"報告 {fn.name}：主軸 {len(rows)}｜新增 {len(add_list)}｜下架 {len(gone_list)}｜調價 {len(chg_list)}｜待查證 {len(pend)}｜行 {len(out)}")
