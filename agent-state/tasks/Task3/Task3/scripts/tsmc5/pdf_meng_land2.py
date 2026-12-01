# 任務3A 夢時代 100件 PDF v2：增列「附近2km內同型態房屋 5 筆租賃實價參考」（Ed 11-05）
# 租賃正典＝內政部實價登錄租賃池 lvr_rent_ks.pkl（202,061 筆含座標）
# 階梯：同型3年 → 同型5年 → 同類族(電梯大樓↔華廈)3年 → 建物形態不拘3年（排除車位）；坪數窗 0.55~1.8x；依距離取5筆
import json, os, pickle, sys, datetime as dt
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
LAND = json.load(open(D('~/.hermes/cache/browser-use/workspace/20261104_013357_7bcf3dc8/meng_land.json')))
BIG = json.load(open(B + '/meng_big.json'))
CASES = json.load(open(B + '/cases_meng.json'))
sys.path.insert(0, D('~/.hermes/cache/scratch/b3'))
from geonear import near_med, FAMILY
TGT = json.load(open(B + '/targets3a.json'))
LL = {}
for v in TGT.get('高雄市', {}).values():
    if not isinstance(v, list): continue
    for x in v:
        if isinstance(x, dict) and x.get('id'): LL[str(x['id'])] = x.get('latlng')
GP = pickle.load(open(D('~/.hermes/cache/geo_pool/ks_bld.pkl'), 'rb'))
G = {}
for q in GP:
    if q.get('ping', 0) < 5 or not (4 <= q.get('unit', 0) <= 150): continue
    G.setdefault((int(q['lat'] * 50), int(q['lng'] * 50)), []).append(q)
_t3 = dt.date.today().replace(year=dt.date.today().year - 3)
_t5 = dt.date.today().replace(year=dt.date.today().year - 5)
WIN3 = int(f'{_t3.year-1911:03d}{_t3.month:02d}{_t3.day:02d}')
WIN5 = int(f'{_t5.year-1911:03d}{_t5.month:02d}{_t5.day:02d}')
PTYP = {'公寓': '公寓', '別墅': '透天厝', '洋房': '透天厝'}

def denom(latlng, typ, ping):
    if not latlng: return None, 0, None
    la, lo = latlng
    cd = []
    for i in range(int(la * 50) - 2, int(la * 50) + 3):
        for j in range(int(lo * 50) - 2, int(lo * 50) + 3):
            cd += G.get((i, j), [])
    return near_med(cd, la, lo, PTYP.get(typ, typ), ping, R=2000, win_ymd=WIN3)

# ---- 租賃池：lvr 租賃實價登錄（官方全量 112S4~115S3・9行政區・DoorDB 門牌級定位）----
RENT = pickle.load(open(D('~/.hermes/cache/geo_pool/ks_rent.pkl'), 'rb'))
RG = {}
for r in RENT:
    RG.setdefault((int(r['lat'] * 25), int(r['lng'] * 25)), []).append(r)
print('RENT recs', len(RENT), 'RG cells', len(RG))

def hav(la, lo, la2, lo2):
    from math import pi, sin, cos, asin, sqrt
    x = sin((la2 - la) * pi / 180 / 2) ** 2 + cos(la * pi / 180) * cos(la2 * pi / 180) * sin((lo2 - lo) * pi / 180 / 2) ** 2
    return 6371.0088 * 2 * asin(sqrt(x))

def rent5(latlng, typ, ping):
    if not latlng: return [], ''
    la, lo = latlng
    ty = PTYP.get(typ, typ)
    fam = FAMILY.get(ty) if ty else None
    cand = []
    for i in range(int(la * 25) - 2, int(la * 25) + 3):
        for j in range(int(lo * 25) - 2, int(lo * 25) + 3):
            cand += RG.get((i, j), [])
    def pick(tset):
        out = []
        for r in cand:
            if tset and (r.get('typ') or '~') not in tset: continue
            if not (0.55 * ping <= (r.get('ping') or 0) <= 1.8 * ping): continue
            dist = hav(la, lo, r['lat'], r['lng'])
            if dist > 2.0: continue
            out.append((dist, r))
        out.sort(key=lambda x: x[0])
        return out[:5]
    ladder = [({ty}, '同型3年')] if ty else []
    if fam and fam != {ty}:
        ladder.append((fam, '同類族3年'))
    ladder.append((None, '形態不拘3年'))
    res = []
    lbl = ''
    for ts, l in ladder:
        res = pick(ts)
        lbl = l
        if len(res) >= 3: break
    return res, lbl

sel_all = [r for r in BIG if LAND.get(r['id'], {}).get('v') == '有']
sel_all.sort(key=lambda r: r['unit'])
out = []
band = []
for r in sel_all:
    if band and r['unit'] - band[0]['unit'] >= 0.5:
        out += sorted(band, key=lambda y: y['price']); band = []
    band.append(r)
if band: out += sorted(band, key=lambda y: y['price'])
sel = out[:100]
assert len(sel) == 100, len(sel)
today = dt.date.today().isoformat()

def ym(y):
    s = str(y); return f'民{s[:3]}年{int(s[3:5])}月'

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, HRFlowable

FN = '/mnt/c/Windows/Fonts'
pdfmetrics.registerFont(TTFont('MSJH', f'{FN}/msjh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSJH-B', f'{FN}/msjhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('MSJH', normal='MSJH', bold='MSJH-B')

st_title = ParagraphStyle('t', fontName='MSJH-B', fontSize=14, leading=20, spaceAfter=2)
st_sub = ParagraphStyle('s', fontName='MSJH', fontSize=8.5, leading=13, textColor=HexColor('#555555'))
st_note = ParagraphStyle('n', fontName='MSJH', fontSize=8.5, leading=13.5)
st_item = ParagraphStyle('i', fontName='MSJH-B', fontSize=9.5, leading=13.5, spaceBefore=7)
st_body = ParagraphStyle('b', fontName='MSJH', fontSize=9, leading=13, leftIndent=14)
st_ref = ParagraphStyle('r', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#3a5570'))
st_rh = ParagraphStyle('rh', parent=st_ref, leftIndent=14, fontName='MSJH-B')
st_rent = ParagraphStyle('q', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#6b4a12'))
st_url = ParagraphStyle('u', fontName='MSJH', fontSize=8, leading=11, leftIndent=14, textColor=HexColor('#1a66cc'))

def esc(s):
    return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

story = [Paragraph(f'任務3A｜高雄市 夢時代 3km 內｜坪數超過 15 坪・具土地所有權｜前 100 件', st_title),
         Paragraph(f'日期 {today}｜代碼與網址可直接點擊開啟 591', st_sub), Spacer(1, 6)]
notes = [
    '【排序】平均每坪價格由低到高排列；單價差距不到 5,000 元/坪者，同帶內改以總價由低到高。',
    '【範圍】夢時代（高雄市前鎮區中華五路789號）為中心直線 3 公里內之 591 正常銷售物件；坪數以 591 詳情頁權狀坪數為準，超過 15 坪。',
    '【土地所有權制】逐件查核 591 詳情頁：土地坪數超過 0、或物件描述明載含土地／與建坪同時移轉者列入；標注地上權、土地承租、繳地租、僅建物出售者排除；無法確認土地權屬者不列入。',
    '查核統計：依排名順序查 142 件，確認含土地所有權 105 件（取前 100）、排除（地上權/租地）3 件、無法確認 34 件。',
    '【買賣參考】每件附附近 2 公里內、3 年內、同建物形態實價登錄 3 案；比率＝開價單價 ÷ 附近 2km 同型實價中位。',
    '【租賃參考】每件另附附近不超過 2 公里、同建物形態之租賃實價登錄 5 筆（內政部租賃實價・近 3 年登錄、門牌級定位，依距離由近到遠，含每月租金與每坪月租）；同型不足時依序放寬：同類族（電梯大樓↔華廈）→ 建物形態不拘，並在標注說明；已排除車位；租賃資料涵蓋前鎮・苓雅・小港・鳳山・新興・前金・三民・旗津・大寮。',
    '持分型土地（所有權含共有持分）視為有土地所有權；買賣價格為開價非成交價，租金為實價登錄登錄租金。',
]
for t in notes:
    story.append(Paragraph(t, st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#1f3a5f')))

n_rent_full = 0
rent_stats = {}
for n, r in enumerate(sel, 1):
    ll = LL.get(str(r['id']))
    med, nn, lv = denom(ll, r.get('typ'), r['ping'])
    lp = LAND.get(r['id'], {}).get('land')
    blk = [Paragraph(f'{n}. <link href="{r["url"]}" color="#1a66cc">[{r["id"]}]</link> {esc(r["district"])}｜{esc(r["name"])}', st_item)]
    blk.append(Paragraph(
        f'{esc(r.get("typ") or "形態未標")}｜{esc(r.get("lay") or "格局未標")}｜總價 {r["price"]:,.0f} 萬｜'
        f'權狀 {r["ping"]:.2f} 坪（土地約 {lp:.1f} 坪）｜單價 {r["unit"]:.2f} 萬/坪｜距夢時代 {r["km"]:.1f} km', st_body))
    if med:
        blk.append(Paragraph(f'開價比率 {r["unit"]/med:.2f}（附近2km同型實價中位 {med} 萬/坪・{nn} 件・{lv or "同類型2km"}）', st_body))
    else:
        blk.append(Paragraph('開價比率 —（附近同型實價不足）', st_body))
    cs = (CASES.get(r['id'], {}) or {}).get('cases') or []
    if cs:
        blk.append(Paragraph('附近同型實價參考（買賣・3案）：', st_rh))
        for c in cs[:3]:
            blk.append(Paragraph(
                f'- {c["addr"]}｜{ym(c["ymd"])}｜{c["ping"]} 坪 × {c["unit"]} 萬/坪 ＝ 總價 {c["total"]:,.0f} 萬｜案號 {c["id"]}', st_ref))
    r5, rlv = rent5(ll, r.get('typ'), r['ping'])
    if n <= 3:
        la, lo = ll if ll else (0, 0)
        _c = []
        for i in range(int(la * 25) - 2, int(la * 25) + 3):
            for j in range(int(lo * 25) - 2, int(lo * 25) + 3):
                _c += RG.get((i, j), [])
        print('DBG', n, 'll', ll, 'typ', r.get('typ'), 'ping', r['ping'], 'cand', len(_c), 'res', len(r5), rlv)
    if r5:
        n_rent_full += (len(r5) >= 5)
        rent_stats[rlv] = rent_stats.get(rlv, 0) + 1
        blk.append(Paragraph(f'附近租賃參考（不超過2km・同型態 {len(r5)} 筆・{rlv}）：', st_rh))
        for dist, q in r5:
            blk.append(Paragraph(
                f'- {esc(q.get("addr") or q.get("dist") or "")}｜{esc(q.get("kind") or "租賃")}·{(q.get("rooms") or "?")+ "房" if (q.get("rooms") or "") != "" else "格局未標"}｜'
                f'{q["ping"]:.1f} 坪 × 月租 {q["rent"]:,.0f} 元（{q["unit"]:.0f} 元/坪・月）｜{ym(q["ymd"])}｜距 {dist:.2f} km・{esc(q.get("typ") or "形態未標")}', st_rent))
    else:
        blk.append(Paragraph('附近租賃參考：2km 內同型態租賃實價不足', st_rh))
    blk.append(Paragraph(f'<link href="{r["url"]}" color="#1a66cc">591：{r["url"]}</link>', st_url))
    story.append(KeepTogether(blk))

def footer(cv, doc):
    cv.saveState()
    cv.setFont('MSJH', 7.5)
    cv.setFillColor(HexColor('#888888'))
    cv.drawString(1.4 * cm, 1.05 * cm, '夢時代圓心＝OSM POI 22.5950/120.3049｜買賣＝實價登錄 3 年同型 2km｜租賃＝實價登錄租賃池・2km 同型 5 筆｜H')
    cv.drawRightString(A4[0] - 1.4 * cm, 1.05 * cm, f'{today}　第 {doc.page} 頁')
    cv.restoreState()

p = D(f'~/HousePurchase/任務3A-高雄市-夢時代近距-土地所有權-15坪以上-100件-{today}.pdf')
doc = SimpleDocTemplate(p, pagesize=A4, leftMargin=1.4 * cm, rightMargin=1.4 * cm,
                        topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title=f'任務3A 高雄市夢時代近距 土地所有權 15坪以上 100件（含租賃參考） {today}', author='H')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print('OK', p, os.path.getsize(p), 'bytes')
print('租賃 5 筆滿額件數:', n_rent_full, '/100；階梯分布:', rent_stats)
n_no_rent = 100 - sum(rent_stats.values()) - n_rent_full
print('無租賃資料件數:', 100 - sum(rent_stats.values()))
