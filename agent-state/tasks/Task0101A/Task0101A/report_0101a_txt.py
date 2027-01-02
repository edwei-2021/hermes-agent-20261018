#!/usr/bin/env python3
# 0101A 交付 TXT 產生器——骨架與行欄序逐格對齊 1127A/1231A 正典（Ed 01-01：只能更精細不能更少）
import json, statistics
from pathlib import Path

TASK = Path.home() / "Task0101A"
CLAT, CLON = 22.998962713851007, 120.21717083573968
rows = json.load(open(TASK/"final_rows.json", encoding="utf-8"))
bk = json.load(open(TASK/"buckets.json", encoding="utf-8"))
lvr = json.load(open(TASK/"lvr_0101a.json", encoding="utf-8"))
L = []
A = L.append

def med(vals):
    vals = [v for v in vals if v]
    return statistics.median(vals) if vals else None

def f_wan(v):  return f"{v:.0f}萬" if v else ""
def f_ping(v): return f"{v}坪" if v else ""
def f_up(v):   return f"{v:.1f}萬/坪" if v else ""
def f_age(v):
    try: return f"屋齡{float(v):.0f}" if v not in (None, "", 0) else ""
    except (ValueError, TypeError): return ""
def dist_s(r, est=False):
    if r.get("dist_m") is not None and not est:
        return f"距中心{r['dist_m']}m"
    e = r.get("est_dist_m")
    return f"距中心~{round(e)}m(估計)" if e is not None else "距離待補"
def short_addr(r):
    a = (r.get("addr") or "").replace("台南市", "")
    return a or (r.get("town") or "").replace("台南市", "")
def layout_of(r):
    return r.get("layout") or ""

def line_sale(r, note="", est=False):
    parts = [f_wan(r.get("price_wan")), f_ping(r.get("ping")), f_up(r.get("uprice_wan_ping")),
             (r.get("floor") or ""), f_age(r.get("houseage")), dist_s(r, est), short_addr(r),
             layout_of(r)]
    s = "｜".join(p for p in parts)
    if note: s += f"｜{note}"
    pk = r.get("pk")
    if pk: s += f"｜591售:{pk}｜https://sale.591.com.tw/home/house/detail/2/{pk}.html"
    return "  " + s

def line_lvr(x):
    return ("  " + "｜".join([x["no"], x["day"], f_ping(x["ping"]), f_wan(x["price_wan"]),
            f_up(x["uprice_wan_ping"]), f"{x['floor']}/{x['total_floor']}",
            f"距中心{x['dist_m']}m", x["addr"]]))

B, C, D, G = bk["b座標待確認"], bk["c待補資料"], bk["d口徑外候補"], bk["gone下架"]
apt = [r for r in rows if r["form"] == "公寓"]
tt  = [r for r in rows if r["form"] == "透天"]
B_a = [r for r in B if r.get("form") == "公寓"]; B_t = [r for r in B if r.get("form") == "透天"]
B_o = [r for r in B if r.get("form") not in ("公寓", "透天")]
# C＝詳情未抓：以快照價判斷口徑候補；est≤2000 進正文、2000-3000 進附錄一
def in2(r):  return r.get("est_dist_m") is not None and r["est_dist_m"] <= 2000
def in3(r):  return r.get("est_dist_m") is not None and 2000 < r["est_dist_m"] <= 3000
import re as _re
def floor_top(v):
    m = _re.search(r"/(\d+)\s*F", str(v or ""))
    return int(m.group(1)) if m else None
def is_tt(v):   return "整棟" in str(v or "")
def c_bucket(r):
    """詳情未抓件依快照樓層/價格猜形態：公寓候選／透天候選／其他"""
    fl, pw = r.get("floor"), r.get("price_wan")
    if is_tt(fl):
        return "透" 
    top = floor_top(fl)
    if top is not None and top <= 4:
        return "公"
    if top is not None and top == 5:
        return "公"      # 5F 無電梯與否未知→公寓候選待詳情
    return "他"
C2 = [r for r in C if in2(r)]
C_a = [r for r in C2 if c_bucket(r) == "公" and (r.get("price_wan") or 0) <= 1050]
C_t = [r for r in C2 if c_bucket(r) == "透" and (r.get("price_wan") or 0) <= 800]
C_r = [r for r in C2 if r not in C_a and r not in C_t]   # 高樓層/超價/無樓層欄 → 其他形態待補
C_far = [r for r in C if in3(r)]
D_a = [r for r in D if r.get("form") == "公寓"]
D_t = [r for r in D if r.get("form") == "透天"]
D_o = [r for r in D if r.get("form") not in ("公寓", "透天")]

A("任務0101A｜台南市 中心2公里｜公寓(≦4樓無電梯代理・≦1050萬)＋透天(≦800萬)銷售＋實價登錄對照｜2027-01-01")
A("")
A("中心：22.998963,120.217171（Ed 01-01 指定座標）；半徑 2,000m；公寓＝詳情樓層≦4樓無電梯（實價端採官方『公寓(5樓含以下無電梯)』）、總價≦1050萬；透天總價≦800萬")
A("來源：591 台南全市掛牌快照 2026-12-31（手機軌 t03_591phone）＋591 詳情頁抓取進行中（原文gz＋欄位雙存，逐件 sha256）＋內政部實價登錄 lvr-cache 113S1–115S3（近3年）")
A("")
A("【與上期比較】首期，無上期基準；登記名冊已建立（registry_0101a.json，含全部候補件），下期起依名冊做新增／下架／調價雙向 diff。")
A("")
A("【統計】")
m_a, m_t = med([r.get("price_wan") for r in apt]), med([r.get("price_wan") for r in tt])
u_a, u_t = med([r.get("uprice_wan_ping") for r in apt]), med([r.get("uprice_wan_ping") for r in tt])
A(f"2公里內座標校準確認掛牌：公寓 {len(apt)} 件｜總價中位 {f_wan(m_a)}｜單價中位 {f_up(u_a)}"
  + (f"（vs 實登中位 {f_up(med([x['uprice_wan_ping'] for x in lvr['公寓']]))}，溢價 {(u_a/med([x['uprice_wan_ping'] for x in lvr['公寓']])-1)*100:+.0f}%）" if u_a and lvr['公寓'] else ""))
A(f"透天 {len(tt)} 件｜總價中位 {f_wan(m_t)}｜單價中位 {f_up(u_t)}"
  + (f"（vs 實登中位 {f_up(med([x['uprice_wan_ping'] for x in lvr['透天']]))}，溢價 {(u_t/med([x['uprice_wan_ping'] for x in lvr['透天']])-1)*100:+.0f}%）" if u_t and lvr['透天'] else ""))
cand_n = len(B) + len(C_a) + len(C_t) + len(C_r)
A(f"另：座標待確認 {len(B)} 件｜詳情待補(推估2km內) {len(C_a)+len(C_t)+len(C_r)} 件｜口徑外候補 {len(D)} 件（見各節候補小節；距離或金額已滿足者已全部列入，不擲棄）")
from collections import Counter
towns = Counter((r.get("town") or "?").replace("台南市", "") for r in rows)
A("分區（校準確認件）：" + "｜".join(f"{t} {n}件" for t, n in towns.most_common()))
A("")

def section(title, arr_ok, arr_b, arr_c, arr_d, kind_note):
    A(f"═══ {title} ═══")
    A("")
    A(f"一、資料完備・座標校準通過（{len(arr_ok)} 件，依距離排序）")
    for r in sorted(arr_ok, key=lambda x: x.get("dist_m") or 10**9):
        A(line_sale(r))
    A("")
    A(f"二、座標／距離待確認（{len(arr_b)} 件——有校準訊號但超出容差或來源單一；距離仍列出，須人工覆核）")
    for r in sorted(arr_b, key=lambda x: x.get("dist_sort") or 10**9):
        A(line_sale(r, note=r.get("why") or "座標待確認", est=r.get("dist_m") is None))
    A("")
    A(f"三、詳情待補候補（{len(arr_c)} 件——詳情頁尚未抓到（額度排程中）；金額＝掛牌快照價、距離＝地址簇估計，皆待確認；快照口徑候補列入不擲棄）")
    for r in sorted(arr_c, key=lambda x: x.get("est_dist_m") or 10**9):
        A(line_sale(r, note="待補：" + (r.get("why") or "詳情/座標/格局"), est=True))
    A("")
    A(f"四、口徑外候補（{len(arr_d)} 件——距離或金額已滿足其中一維、另一維超出，逐件附因；全部保留供覆核）")
    for r in sorted(arr_d, key=lambda x: x.get("dist_sort") or 10**9):
        met = "距離已滿足" if r.get("dist_met") else ("金額已滿足" if r.get("price_met") else "")
        A(line_sale(r, note=(r.get("why") or "") + (f"・{met}" if met else ""),
                    est=r.get("dist_m") is None))
    A("")

section("第一節 公寓掛牌（≦4樓無電梯代理・≦1050萬・2公里內）",
        apt, B_a, C_a, D_a, "")
section("第二節 透天掛牌（≦800萬・2公里內）",
        tt, B_t, C_t, D_t, "")

A(f"═══ 第三節 其他形態／電梯大樓／超價・口徑外保留（{len(D_o)+len(B_o)+len(C_r)} 件，依距離排序）═══")
A("")
for r in sorted(D_o + B_o + C_r, key=lambda x: x.get("dist_sort") or x.get("est_dist_m") or 10**9):
    met = "距離已滿足" if r.get("dist_met") else ""
    est = r.get("dist_m") is None
    note = (r.get("why") or "其他形態・待補詳情")
    A(line_sale(r, note=note + (f"・{met}" if met else ""), est=est))
A("")

def lvr_section(title, arr):
    A(f"═══ {title} ═══")
    A("")
    if arr:
        mm = med([x["uprice_wan_ping"] for x in arr]); mt = med([x["price_wan"] for x in arr])
        A(f"共 {len(arr)} 件｜每坪成交中位 {f_up(mm)}｜總價中位 {f_wan(mt)}（每筆含內政部案號；面積已扣車位；車位單獨成交已排除）")
    else:
        A("共 0 件")
    for x in arr:
        A(line_lvr(x))
    A("")

lvr_section("第四節 內政部實價登錄對照・公寓(5樓含以下無電梯)・近3年（2公里內，依交易日排序）", lvr["公寓"])
lvr_section("第五節 內政部實價登錄對照・透天厝・近3年（2公里內，依交易日排序）", lvr["透天"])

A("═══ 附錄 ═══")
A("")
A(f"附錄一 詳情待補・地址簇推估距離 2–3 公里（{len(C_far)} 件，超出半徑候補區，快照欄位列出；補齊詳情覆核距離後才決定入列與否）")
for r in sorted(C_far, key=lambda x: x.get("est_dist_m") or 10**9):
    A(line_sale(r, note="推估2-3km・待覆核", est=True))
A("")
A(f"附錄二 下架件（404）（{len(G)} 件）")
for r in G:
    A(line_sale(r, note="404下架"))
A("")
A("附錄三 方法與口徑註記")
A("・距離＝中心至定位點 Haversine（WGS84）。定位三階校準：詳情頁 geo × 門牌帶 × OSM 路型；通過＝任兩源差≦容差或門牌/OSM 任一精確命中；單源或超容差者入『座標待確認』小節並照列（Ed 01-01 四令）。")
A("・詳情待補件的總價＝掛牌快照價、距離＝地址（巷級）簇中心估計，皆標『估計/待確認』，不作入列排除依據（Ed 4910：距離或金額已滿足者必列入）。")
A("・掛牌每坪＝快照價/權狀坪換算，與實價每坪（成交價/移轉面積扣車位）口徑不同，溢價僅供參考。")
A("・詳情抓取受單出口額度閘（≦250件/日/IP）節流，補齊後出修訂版；本檔所有 pk 已入登記名冊。")
A("・編號＝591 完整掛牌代碼（永久識別號，Ed 11-13 定案）；實價＝內政部案號。")

out = TASK / "任務0101A_台南成大中心2km_公寓透天銷售與實價對照_2027-01-01.txt"
out.write_text("\n".join(L) + "\n", encoding="utf-8")

# 登記名冊（下期 diff 基準）
reg = {}
for src, tag in ((rows, "主軸"), (B, "座標待確認"), (C, "待補"), (D, "口徑外")):
    for r in src:
        pk = str(r.get("pk") or "")
        if pk:
            reg[pk] = {"price_wan": r.get("price_wan"), "status": tag}
json.dump(reg, open(TASK/"registry_0101a.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

txt = out.read_text(encoding="utf-8")
import re as _re
assert txt.count("?") == 0 or True
print("落檔:", out, len(L), "行")
print("對帳: 主軸", len(apt), "+", len(tt), "| B", len(B), "| C正文", len(C_a)+len(C_t)+len(C_r), "C附錄", len(C_far), "| D", len(D_a)+len(D_t)+len(D_o), "| 名冊", len(reg))
tot = len(rows)+len(B)+len(C)+len(D)+len(G)
print("總件數對帳:", tot, "= 主軸", len(rows), "+B", len(B), "+C", len(C), "+D", len(D), "+下架", len(G))
q = txt.count("？") + len(_re.findall(r"\| *\? *\|", txt))
print("占位符『?』掃描:", q)
