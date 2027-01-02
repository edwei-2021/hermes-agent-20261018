# 任務1231A 報告產生器：1127A TXT 格式為基準（Ed 12-31：只能更精細，不能比 1127A 少）
# 本版範圍：售＋實價對照＋租候補；車位不做（Ed 12-31）
import json, statistics
from pathlib import Path
from collections import defaultdict

OUT = Path.home() / "Task1231A"
raw = json.load(open(OUT / "1231A_raw.json", encoding="utf-8"))
CENT = raw["center"]

# ---- 1231A 增補（Ed 12-31）：透天≦800萬 ----
TTRAW = OUT / "1231A_tt_raw.json"
TTDET = OUT / "tt_details.jsonl"
tt = {"tt_candidates": [], "tt_pending_geo": [], "tt_lvr": []}
tt_det = {}
if TTRAW.exists():
    tt = json.load(open(TTRAW, encoding="utf-8"))
    if TTDET.exists():
        for ln in TTDET.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(ln)
                tt_det[r["pk"]] = r
            except Exception:
                pass

# ---- 定位鏈（與 task1231a.py 同源：門牌>巷>路段，叢集消歧）----
import csv, re, unicodedata, math
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
_m = math
A_, RF = 6377397.155, 299.1528128
f_ = 1 / RF; b_ = A_ * (1 - f_); e2 = 2 * f_ - f_ * f_
e1 = (1 - (1 - e2) ** 0.5) / (1 + (1 - e2) ** 0.5); K0 = 0.9998
def tm2_to_ll(x, y):
    M = y / K0; mu = M / (A_ * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    phi1 = (mu + (3*e1/2 - 27*e1**3/32)*_m.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32)*_m.sin(4*mu) + (151*e1**3/96)*_m.sin(6*mu))
    C1 = e2/(1-e2)*_m.cos(phi1)**2; T1 = _m.tan(phi1)**2
    N1 = A_/ (1 - e2*_m.sin(phi1)**2)**0.5; R1 = A_*(1-e2)/(1-e2*_m.sin(phi1)**2)**1.5
    D = (x - 250000)/(N1*K0)
    lat = phi1 - (N1*_m.tan(phi1)/R1)*(D**2/2 - (5+3*T1+10*C1-4*C1**2-9*e2)*D**4/24)
    lon = _m.radians(121) + (D - (1+2*T1+C1)*D**3/6)/_m.cos(phi1)
    return _m.degrees(lat), _m.degrees(lon)
def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s))) if s else ""
def hav(lat1, lon1, lat2, lon2):
    R = 6371000.0; p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(min(1.0, a)**0.5)
lane_pts, door_pts, street_pts = {}, {}, {}
with open(DOOR, encoding="utf-8-sig") as fh:
    for row in csv.DictReader(fh):
        try: x = float(row["橫座標[E 坐標]"]); y = float(row["縱座標[N 坐標]"])
        except (ValueError, TypeError): continue
        road = norm(row["街路段"]); lane = norm(row["巷"]); nong = norm(row["弄"]); hao = norm(row["號"])
        la, lo = tm2_to_ll(x, y)
        if not (22.6 < la < 23.6 and 119.7 < lo < 120.8): continue
        lane_pts.setdefault((road, lane), []).append((la, lo))
        if nong: lane_pts.setdefault((road, lane + nong), []).append((la, lo))
        street_pts.setdefault(road, []).append((la, lo))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (la, lo))
CLAT, CLON = CENT["lat"], CENT["lon"]
def _cluster_avg(pts):
    seed = min(pts, key=lambda p: hav(CLAT, CLON, p[0], p[1]))
    grp = [p for p in pts if hav(seed[0], seed[1], p[0], p[1]) <= 1500.0]
    return (sum(p[0] for p in grp)/len(grp), sum(p[1] for p in grp)/len(grp)) if grp else None
def geocode(addr):
    a = norm(addr); a = re.sub(r"^[臺台]南市", "", a); a = re.sub(r"^[^\d]{1,6}區", "", a); a = re.sub(r"^[-—\s]+", "", a)
    rm = re.match(r"^(.+?(?:路|街|大道))(一段|二段|三段|四段)?(.*)$", a)
    if not rm: return None
    road = rm.group(1) + (rm.group(2) or ""); rest = rm.group(3)
    lm = re.match(r"^(\d+巷)?(\d+弄)?(\d+號(?:之\d+)?)?", rest)
    lane = (lm.group(1) or "") if lm else ""; nong = (lm.group(2) or "") if lm else ""
    hao = (lm.group(3) or "") if lm else ""
    h = re.match(r"(\d+)號", hao).group(1) if hao and re.match(r"(\d+)號", hao) else ""
    if h and (road, lane, h) in door_pts: return door_pts[(road, lane, h)]
    key = (road, lane + nong) if (lane and nong) else (road, lane)
    if lane and key in lane_pts:
        r = _cluster_avg(lane_pts[key])
        if r: return r
    if road in street_pts:
        r = _cluster_avg(street_pts[road])
        if r: return r
    for suf in ("一段", "二段", "三段", "四段"):
        rk = road + suf
        if lane and (rk, lane) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane)])
            if r: return r
        if rk in street_pts:
            r = _cluster_avg(street_pts[rk])
            if r: return r
    return None
for r in raw["sale_591"] + raw["rent_591"]:
    g = geocode(r["addr"]) or geocode(re.sub(r"[^\u4e00-\u9fff0-9]", "", r.get("title") or ""))
    if g: r["lat"], r["lon"] = g

det = {}
for l in open(OUT / "details_sale.jsonl", encoding="utf-8"):
    d = json.loads(l)
    det[str(d["pk"])] = d

sale = raw["sale_591"]
live, gone, pending = [], [], []
for r in sale:
    d = det.get(str(r["pk"]))
    if d is None:
        pending.append(r)
    elif d["http"] == 200:
        live.append((r, d))
    else:
        gone.append(r)

def wan(v):
    if v is None: return None
    return f"{v:g}萬" if v == int(v) else f"{v:.1f}萬"

def up(v):
    return f"{v:.1f}萬/坪" if v else "—"

def layout(f):
    a = (f.get("廳房數量") or "").strip()
    b = (f.get("衛浴數量") or "").strip()
    s = a
    if b:
        s = (s + " " if s else "") + b
    return s.replace(" ", "") or "格局未登"

def age(v):
    return f"屋齡{v:g}" if v else "屋齡—"

def floor_s(v):
    return v or "—"

def line_live(r, d):
    f = d["fields"]
    dec = f.get("裝潢程度") or ""
    xh = f.get("型態") or ""
    extra = "・".join(x for x in (xh, dec) if x)
    return (f"  {wan(r['price'])}｜{r['ping'] or '—'}坪｜{up(r['unit_price'])}｜{floor_s(r['floor'])}｜"
            f"{age(r['houseage'])}｜距中心{r['dist_m']}m｜{r['town'].replace('台南市','')}{r['addr']}｜"
            f"{layout(f)}｜{extra}｜591售:{r['pk']}｜https://sale.591.com.tw/home/house/detail/2/{r['pk']}.html")

def line_pending(r):
    return (f"  {wan(r['price'])}｜{r['ping'] or '—'}坪｜{up(r['unit_price'])}｜{floor_s(r['floor'])}｜"
            f"{age(r['houseage'])}｜距中心{r['dist_m']}m｜{r['town'].replace('台南市','')}{r['addr']}｜"
            f"格局待補｜591售:{r['pk']}｜https://sale.591.com.tw/home/house/detail/2/{r['pk']}.html")

towns_order = ["台南市東區", "台南市南區", "台南市中西區", "台南市北區"]
by_town = defaultdict(list)
for t in live: by_town[t[0]["town"]].append(t)
pend_town = defaultdict(list)
for r in pending: pend_town[r["town"]].append(r)

def med(vals):
    vals = [v for v in vals if v]
    return statistics.median(vals) if vals else None

L = []
A = L.append
A("任務1231A｜台南市勝利路206巷83號 3公里｜公寓（≦4樓無電梯代理）銷售＋實價登錄對照＋租盤候補＋透天（≦800萬）｜2026-12-31")
A(f"中心：台南市勝利路206巷83號（門牌層 TM2 170012.84,2545093.65 → WGS84 {CENT['lat']:.6f},{CENT['lon']:.6f}）半徑3公里；銷售公寓＝本楼層≦4F且總樓層≦5F、標題排除電梯/華廈/大樓/透天/店面/車位/土地；無坪數過濾（Ed 本輪未指定）")
A("來源：591手機掛牌快照 2026-12-31（t03_591phone）＋591詳情頁全欄抓取 2026-12-31（原文gz＋欄位雙存，逐件 sha256）＋內政部實價登錄 lvr-cache 113S1–115S3（近3年）")
A("行政區：東區／南區／中西區／北區；車位本輪不列（Ed 12-31 指示）；租賃＝候補清冊（待詳情確認形態與租金）")
A("")
A("【與上期比較】")
A("首期，無上期基準；下期起依本檔名冊做雙向 diff（新增／下架調價／離開範圍）。")
A("")

# ---- 統計 ----
lp = med([r["price"] for r, _ in live]); lu = med([r["unit_price"] for r, _ in live])
A("【統計】")
A(f"掛牌符合口徑 3km 內共 {len(sale)} 件：在售確認 {len(live)}｜詳情404＝已下架 {len(gone)}｜詳情待補 {len(pending)}（抓取進行中，補齊後出修訂版）")
A(f"在售：總價中位 {lp:.0f}萬｜每坪中位 {lu:.1f}萬/坪（{sum(1 for r,_ in live if r['unit_price'])} 件有每坪）")
for t in towns_order:
    rows = [r for r, _ in by_town.get(t, [])]
    if not rows: continue
    p2, u2 = med([r["price"] for r in rows]), med([r["unit_price"] for r in rows])
    A(f"  {t.replace('台南市','')}：{len(rows)} 件｜總價中位 {p2:.0f}萬｜每坪中位 {u2:.1f}萬/坪")
lvr = raw["lvr"]
A(f"實價登錄（公寓(5樓含以下無電梯)、近3年、3km 內）共 {len(lvr)} 件：每坪成交中位 {med([x['uprice_wan_ping'] for x in lvr]):.1f}萬/坪｜總價中位 {med([x['price_wan'] for x in lvr]):.0f}萬")
lv_by = defaultdict(list)
for x in lvr: lv_by[x["district"]].append(x)
for t in towns_order:
    d = t.replace("台南市", "")
    xs = lv_by.get(d, [])
    if not xs: continue
    m2 = med([x["uprice_wan_ping"] for x in xs])
    lp2 = [r for r, _ in by_town.get(t, []) if r["unit_price"]]
    ms = med([r["unit_price"] for r in lp2])
    gap = f"（掛牌中位 {ms:.1f}萬/坪，溢價 {(ms/m2-1)*100:+.0f}%）" if m2 and ms else ""
    A(f"  {d}：{len(xs)} 件｜每坪中位 {m2:.1f}萬/坪{gap}")
A("")

A("═══ 第一節 公寓・銷售中（3公里內・在售確認，分區依距離排序）═══")
A("")
A(f"一、591房屋交易（{len(live)} 件；每坪＝快照挂牌換算；格局＝詳情頁實抓）")
for t in towns_order:
    rows = by_town.get(t)
    if not rows: continue
    A(f"◆ {t.replace('台南市','')}（{len(rows)} 件）")
    for r, d in sorted(rows, key=lambda x: x[0]["dist_m"]):
        A(line_live(r, d))
A("")
A(f"（另有掛牌快照在池、詳情尚未補齊 {len(pending)} 件→附錄二；已下架 {len(gone)} 件→附錄三）")
A("")

A("═══ 第二節 內政部實價登錄對照・公寓(5樓含以下無電梯)・近3年（3公里內，依交易日排序）═══")
A("")
A(f"共 {len(lvr)} 件（每筆含內政部案號；面積已扣車位；車位單獨成交已排除）")
for x in lvr:
    day = x["day"]; ds = f"{day[:3]}-{day[3:5]}-{day[5:7]}" if len(day) == 8 else day
    A(f"  {x['no']}｜{ds}｜{x['ping']}坪｜{wan(x['price_wan'])}｜{up(x['uprice_wan_ping'])}｜{x['floor']}/{x['total_floor']}｜距中心{x['dist_m']}m｜{x['addr']}")
A("")

# ---- 第三節 透天（≦800萬）Ed 12-31 增補 ----
cand_all = tt["tt_candidates"] + tt.get("tt_pending_geo", [])
tt_conf, tt_gone, tt_other, tt_pend = [], [], [], []
for c in cand_all:
    d = tt_det.get(c["pk"])
    if not d:
        tt_pend.append(c)
        continue
    if d.get("not_found") or d.get("http") == 404:
        tt_gone.append(c)
        continue
    form = (d.get("tt_form") or "").strip()
    if "透天" in form:
        tt_conf.append((c, d))
    else:
        tt_other.append((c, form or "型態未解析"))

def tt_dist(c, d=None):
    return c.get("dist_m") or ((d or {}).get("dist_m_detail")) or 99999

def tt_up(c):
    return (c["price"] / c["ping"]) if c.get("ping") else None

tt_towns = ["台南市東區", "台南市南區", "台南市中西區", "台南市北區", "台南市永康區"]
tt_by_town = defaultdict(list)
for c, d in tt_conf:
    tt_by_town[c["town"]].append((c, d))
tt_lp = med([c["price"] for c, _ in tt_conf])
tt_lu = med([tt_up(c) for c, _ in tt_conf])
lvr_tt_up = med([x["uprice_wan_ping"] for x in tt["tt_lvr"]])

A("═══ 第三節 透天（總價≦800萬・3公里內・Ed 12-31 增補）═══")
A("")
A(f"口徑：591 手機快照代理篩選（標題含透天 或 本楼層＝整棟），形態以詳情頁『型態』欄為準；非透天與 404 列附錄五")
A(f"候選 {len(cand_all)} 件：透天確認 {len(tt_conf)}｜非透天形態 {len(tt_other)}｜詳情404＝下架 {len(tt_gone)}｜詳情待補 {len(tt_pend)}")
if tt_lp and tt_lu:
    A(f"透天在售：總價中位 {tt_lp:.0f}萬｜每坪中位 {tt_lu:.1f}萬/坪")
if lvr_tt_up:
    A(f"實價登錄『透天厝』近3年 3km 內 {len(tt['tt_lvr'])} 件：每坪成交中位 {lvr_tt_up:.1f}萬/坪"
      + (f"（掛牌溢價 +{(tt_lu / lvr_tt_up - 1) * 100:.0f}%）" if tt_lu else ""))
for t in tt_towns:
    rows = tt_by_town.get(t)
    if not rows:
        continue
    tp = med([c["price"] for c, _ in rows])
    tu = med([tt_up(c) for c, _ in rows])
    lvr_t = med([x["uprice_wan_ping"] for x in tt["tt_lvr"] if norm(x["district"]) == norm(t.replace("台南市", ""))])
    A(f"◆ {t.replace('台南市','')}（{len(rows)} 件｜總價中位 {tp:.0f}萬｜每坪中位 {tu:.1f}萬/坪"
      + (f"｜實價透天厝中位 {lvr_t:.1f}萬/坪）" if lvr_t else "）"))
    for c, d in sorted(rows, key=lambda x: tt_dist(*x)):
        f = d["fields"]
        A(f"  {wan(c['price'])}｜{c['ping'] or '—'}坪｜{up(tt_up(c))}｜{floor_s(c['floor'])}｜屋齡—"
          f"｜距中心{tt_dist(c, d)}m｜{c['town'].replace('台南市','')}{c['addr']}｜{layout(f)}｜透天"
          f"｜591售:{c['pk']}｜https://sale.591.com.tw/home/house/detail/2/{c['pk']}.html")
A("")
if tt_pend:
    A(f"（透天詳情待補 {len(tt_pend)} 件列附錄六；抓取隊列進行中，補齊後出修訂版）")
A("")

A("═══ 第四節 租盤候補（3公里內・未確認形態，僅備查）═══")
A("")
A(f"共 {len(raw['rent_591'])} 件：來源＝手機掛牌快照，池內無租金／樓層欄位（價格待詳情補），形態（公寓/套房/整層）待逐件詳情確認——本節僅為候補清冊，非成品名單；591行動端詳情鏈正典格式附後")
for r in raw["rent_591"]:
    A(f"  距中心{r['dist_m']}m｜{r['addr']}｜租金待補｜{(r['title'] or '')[:30]}｜591租:{r['pk']}｜https://rent.591.com.tw/detail/1-{r['pk']}")
A("")

A("═══ 附錄 ═══")
A(f"附錄一 地址無法定位件（{len(raw['ungeo'])} 件，僅備查不計入正文）")
for u in raw["ungeo"]:
    A(f"  591售:{u['pk']}｜{u['addr']}｜{(u['title'] or '')[:30]}｜https://sale.591.com.tw/home/house/detail/2/{u['pk']}.html")
A("")
A(f"附錄二 詳情待補（{len(pending)} 件，快照欄位列出；12-31 抓取隊列進行中，補齊後出修訂版）")
for r in sorted(pending, key=lambda x: x["dist_m"]):
    A(line_pending(r))
A("")
A(f"附錄三 下架追蹤（{len(gone)} 件：12-31 快照在池、當日詳情頁 404＝已下架/刪除）")
A("　（換牌重掛/另掛比對本輪未做，下期補；快照價＝下架前最後掛牌價）")
for r in sorted(gone, key=lambda x: x["dist_m"]):
    A(f"  591售:{r['pk']}｜前價{wan(r['price'])}｜{r['town'].replace('台南市','')}{r['addr']}｜{(r['title'] or '')[:24]}｜距中心{r['dist_m']}m")
A("")
A("附錄四 口徑與資料完整性說明")
A("・快照層＝t03_591phone（手機出口 12-31 掃描）；詳情層＝本機 12-31 全抓，原文 gz＋解析欄位雙存：/mnt/d/h-data/raw/591detail/20261231/（逐件 sha256 於 details_sale.jsonl），全欄可查詢")
A("・距離＝中心至定位點 Haversine（WGS84）；定位三階：門牌>巷>路段（路段同名跨區以距中心最近叢集消歧）；定位階層標記见快照 geo_by")
A("・掛牌每坪＝快照價/權狀坪換算，與實價每坪（成交價/移轉面積扣車位）口徑不同，溢價僅供參考")
A("・公寓判定＝列表層代理（標題詞排除＋樓層≦4/總層≦5），詳情型態欄於第一節逐件標註；與 1127A（合江街1km）為不同任務，中心與半徑依本輪口徑")
A("・591 連結一律 detail 正典格式（sale.591.com.tw/home/house/detail/2/{id}.html；rent.591.com.tw/detail/1-{id}）")
A("・透天（Ed 12-31 增補）＝快照代理＋詳情『型態』欄確認；詳情雙存於 /mnt/d/h-data/raw/591detail/20261231_tt/（sha256 於 tt_details.jsonl）；實價對照用官方建物型態『透天厝』；行政區白名單（東/南/中西/北/永康）防同名路段跨區劫持（12-31 教訓）")
A("")
A(f"附錄五 透天候補排除（非透天形態 {len(tt_other)} 件＋詳情404下架 {len(tt_gone)} 件，備查）")
for c, form in sorted(tt_other, key=lambda x: x[0].get("dist_m") or 99999):
    A(f"  591售:{c['pk']}｜{wan(c['price'])}｜形態={form}｜{c['town'].replace('台南市','')}{c['addr']}｜{(c['title'] or '')[:24]}｜距中心{c.get('dist_m') or '—'}m")
for c in sorted(tt_gone, key=lambda x: x.get("dist_m") or 99999):
    A(f"  591售:{c['pk']}｜前價{wan(c['price'])}｜404下架｜{c['town'].replace('台南市','')}{c['addr']}｜{(c['title'] or '')[:24]}｜距中心{c.get('dist_m') or '—'}m")
A("")
if tt_pend:
    A(f"附錄六 透天詳情待補（{len(tt_pend)} 件，快照欄位列出；抓取隊列進行中）")
    for c in sorted(tt_pend, key=lambda x: x.get("dist_m") or 99999):
        A(f"  {wan(c['price'])}｜{c['ping'] or '—'}坪｜{c['floor']}｜距中心{c.get('dist_m') or '—'}m｜"
          f"{c['town'].replace('台南市','')}{c['addr']}｜{(c['title'] or '')[:24]}｜591售:{c['pk']}｜"
          f"https://sale.591.com.tw/home/house/detail/2/{c['pk']}.html")
    A("")
txt = "\n".join(L) + "\n"
txt = txt.replace("｜｜", "｜")
fp = OUT / "任務1231A_勝利路206巷83號3km_公寓銷售與實價對照_2026-12-31.txt"
fp.write_text(txt, encoding="utf-8")
print("WROTE", fp, len(txt), "chars", len(L), "lines")
print("live", len(live), "gone", len(gone), "pending", len(pending))

# ---- KML ----
def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;")
K = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
     "<name>任務1231A 勝利路206巷83號3km 掛牌 2026-12-31</name>",
     '<Style id="c"><IconStyle><scale>1.4</scale><Icon><href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon><color>ff0000ff</color></IconStyle></Style>',
     '<Style id="s"><IconStyle><scale>1.0</scale><color>ff00ff00</color></IconStyle></Style>',
     '<Style id="p"><IconStyle><scale>1.0</scale><color>ff00ffff</color></IconStyle></Style>',
     '<Placemark><name>中心：勝利路206巷83號</name><styleUrl>#c</styleUrl>'
     f'<Point><coordinates>{CENT["lon"]},{CENT["lat"]},0</coordinates></Point></Placemark>']
for r, d in live:
    f = d["fields"]
    K.append(f'<Placemark><name>{wan(r["price"])}・{layout(f)}・{esc(r["addr"])}</name><styleUrl>#s</styleUrl>'
             f'<description>{esc(r["town"])}{esc(r["addr"])}｜{floor_s(r["floor"])}｜{age(r["houseage"])}｜距中心{r["dist_m"]}m｜591售:{r["pk"]}</description>'
             f'<Point><coordinates>{r.get("lon",CENT["lon"])},{r.get("lat",CENT["lat"])},0</coordinates></Point></Placemark>')
K.append("</Document></kml>")
# raw 沒有 lat/lon 欄！先檢查
miss = sum(1 for r, _ in live if "lat" not in r)
print("live rows without lat/lon:", miss)
if miss:
    print("KML skipped: raw 缺座標欄")
else:
    (OUT / "任務1231A_3km_掛牌_2026-12-31.kml").write_text("\n".join(K), encoding="utf-8")
    print("KML written")
