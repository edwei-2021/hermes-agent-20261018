# 任務5A 正式版渲染（正典＝t5a_pdf1113 結構；11-20 快照×11-21 覆核×含信義房屋Ⓢ章）
import json, os, re, collections, datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)
DATA = os.path.expanduser('~/Task5/data/t5a1120')
OUT = os.path.expanduser('~/HousePurchase')
main = json.load(open(DATA + '/main.json', encoding='utf-8'))
ver = json.load(open(DATA + '/verify.json', encoding='utf-8'))
ex = json.load(open(DATA + '/excluded.json', encoding='utf-8'))
sel5 = json.load(open(DATA + '/sel5.json', encoding='utf-8'))
ex5 = json.load(open(DATA + '/excl5.json', encoding='utf-8'))
CASES = json.load(open(DATA + '/cases.json', encoding='utf-8'))
RENTS = json.load(open(DATA + '/rents_live.json', encoding='utf-8')) if os.path.exists(DATA + '/rents_live.json') else {}
URB_RAW = json.load(open(DATA + '/1110a1120_tiered.json', encoding='utf-8'))
URB = {str(x.get('id')): x for x in URB_RAW} if isinstance(URB_RAW, list) else URB_RAW
AUC = json.load(open(DATA + '/auc_ch.json', encoding='utf-8'))
SY = json.load(open(DATA + '/sinyi_items.json', encoding='utf-8')) if os.path.exists(DATA + '/sinyi_items.json') else []
prev = json.load(open(DATA + '/prev_ids.json', encoding='utf-8'))
PREV_ALL = set(prev['ALL'])
STATUS = json.load(open(DATA + '/status1120.json', encoding='utf-8')) if os.path.exists(DATA + '/status1120.json') else {}
GONE = json.load(open(DATA + '/gone_in_report_1120.json', encoding='utf-8')) if os.path.exists(DATA + '/gone_in_report_1120.json') else []
GN = json.load(open(DATA + '/gonedetail1120.json', encoding='utf-8')) if os.path.exists(DATA + '/gonedetail1120.json') else {}
GNMAP = {k: v for k, v in GN.items()}
ZMAP = {'第1區域': 'Z1大同中山松山', '第2區域': 'Z2信義北', '第3區域': 'Z3三多'}
def _zfix(lst):
    for x in lst:
        for _k in ('price', 'unit', 'qz', 'td', 'age'):
            if isinstance(x.get(_k), str):
                _t = re.sub(r'[^\d.]', '', x[_k])
                x[_k] = float(_t) if _t else None
        if x.get('unit') is None and x.get('price') and x.get('qz'):
            x['unit'] = round(x['price'] * 10000 / x['qz'])
        if x.get('unit') is None:
            x['unit'] = 0
        for _k in ('qz', 'age', 'floor'):
            x.setdefault(_k, '')
        if x.get('zone'):
            continue
        zs = x.get('zones') or []
        if isinstance(zs, str):
            zs = [zs]
        names = sorted({ZMAP.get(z, z) for z in zs if z}, key=lambda v: v[1])
        x['zone'] = '+'.join(names) if names else 'Z1大同中山松山'
for _l in (main, ver, ex, sel5, ex5):
    _zfix(_l)
PIDX = {}
for _f in ('prev_main.json', 'prev_sel5.json', 'prev_verify.json'):
    if os.path.exists(DATA + '/' + _f):
        for x in json.load(open(DATA + '/' + _f, encoding='utf-8')):
            PIDX[str(x['id'])] = x
for g in GONE:
    p = PIDX.get(str(g.get('id')))
    if p:
        for k, v in p.items():
            g.setdefault(k, v)
        g.setdefault('lift', bool(p.get('elev')))
        g.setdefault('price', p.get('price'))
        g.setdefault('unit', p.get('unit'))
_zfix(GONE)
def _gone(a):
    for g in GONE:
        if g.get('addr') == a:
            return g
    return None
try:
    pdfmetrics.registerFont(TTFont('MSJH', '/mnt/c/Windows/Fonts/msjh.ttf'))
    pdfmetrics.registerFont(TTFont('MSJHB', '/mnt/c/Windows/Fonts/msjhbd.ttf'))
    F, FB = 'MSJH', 'MSJHB'
except Exception:
    pdfmetrics.registerFont(UnicodeCIDFont('HeiseiMin-W3'))
    pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
    F, FB = 'HeiseiMin-W3', 'HeiseiKakuGo-W5'
NAVY, GRAY, FAINT, LINE = colors.HexColor('#1a355e'), colors.HexColor('#5b6470'), colors.HexColor('#8b939e'), colors.HexColor('#d7dce2')
GOLD = colors.HexColor('#8a6d00')
S = ParagraphStyle('b', fontName=F, fontSize=7.6, leading=11)
SC = ParagraphStyle('c', parent=S, alignment=1, fontName=FB, fontSize=17, leading=24)
SS = ParagraphStyle('s', parent=S, alignment=1, fontSize=9.5, leading=14, textColor=NAVY, fontName=FB)
SEC = ParagraphStyle('sec', fontName=FB, fontSize=12.5, leading=17, textColor=NAVY, spaceBefore=6, spaceAfter=3)
NOTE = ParagraphStyle('note', parent=S, fontSize=8.2, leading=12.5, textColor=GRAY, spaceAfter=4)
BLK = ParagraphStyle('blk', parent=S, fontSize=8.3, leading=12.5, spaceAfter=2)
COL = ParagraphStyle('col', parent=S, fontSize=7.2, leading=10)
COLH = ParagraphStyle('colh', parent=COL, fontName=FB, textColor=NAVY)
ZORDER = {'Z1大同中山松山': 0, 'Z1大同中山松山+Z2信義北': 1, 'Z1大同中山松山+Z3三多': 2, 'Z3三多': 3, 'Z2信義北': 4}
def zkey(z):
    return (ZORDER.get(z, 9), z)
def _lt(x):
    return x.get('lift') if x.get('lift') is not None else (x.get('elevator') == 1)
NORMAL = [x for x in main if not x.get('special')]
SPECIAL = [x for x in main if x.get('special')]
SMALL = [x for x in main if x.get('small')]
GROUPS = []
for z in sorted({x['zone'] for x in NORMAL}, key=zkey):
    for bn in sorted({x['band'] for x in NORMAL if x['zone'] == z}):
        items = [x for x in NORMAL if x['zone'] == z and x['band'] == bn]
        if items:
            GROUPS.append((z, bn, items))
ELEV = sorted(sel5, key=lambda x: x.get('band_rank', 9))
ELEV_NS = [x for x in ELEV if x['id'] not in {e['id'] for e in ex5}]
nA, nB, nS = len(NORMAL) + len(SPECIAL), len(ELEV), len(SY)
doc_title = f'任務5A｜臺北市三區域住宅（591×信義房屋）｜一般 {nA}＋電梯 {nB}＋信義Ⓢ {nS} 件｜11-20 快照'
story = [Paragraph('任務5A｜臺北市三區域（大同·中山·松山＋信義北＋三多）<br/>低總價公寓（1–3樓）＋低公設電梯住宅 × 591×信義房屋', SC),
         Spacer(1, 3 * mm),
         Paragraph(f'篩選基準：11-20 掛牌快照 × 上架狀態覆核（m.591＋桌面頁雙通道）｜快照＝11-20 全量重扫（池＝11-20 ∪ 11-13，已下架不列正文）｜{datetime.date.today()}', SS), Spacer(1, 2.5 * mm)]
story += [Paragraph(
    '規則 v6.1：①公寓＝無電梯、現層 1–3 樓（含一樓）、權狀 ≥20 坪（19 坪以下另列附錄二）、2 房以上（1 房＋獨立廚房例外）、單價 ≤115 萬/坪、總價 ≤3,000 萬；'
    '②電梯住宅＝權狀 >15 坪、2 房以上、公設比 ≤20%、單價 ≤115 萬/坪、總價 ≤3,000 萬；③地段（座標落入矩形框）：Z1 大同·中山·松山／Z2 信義北（信義區北界、忠孝東路七段、虎山・四獣）／Z3 三張犁・樂業・三多（四兽南界）。', NOTE)]
story += [Paragraph(
    f'標註說明：【新增】＝不在 11-13 正式版名單、本波 11-20 快照與覆核通過進正文；【下架】＝原正文件經雙通道＋實價履約＋「掛牌編號」另掛三線查證確認下架，移至附錄四、附錄六；'
    '每坪地價（＝總價÷登載地坪，含建物值）標「未登載」＝591 該件地坪欄位未登載（經掛牌頁與建案頁雙查）＝無資料可算，非零、非漏；「待補單價」＝含車位價、拆出不含車位單價待補，其每坪地價僅供參考。含法定空地、一樓帶院等條件者見「空地線索」欄。'
    '本波另有特殊放行件另列。', NOTE)]
story += [Paragraph(
    f'本波基線：11-20 全量重掃＋覆核＝正文 {nA}＋{nB} 件（含新增 {sum(1 for x in main + sel5 if str(x["id"]) not in PREV_ALL)} 件）、'
    f'下架 {len(GONE)} 件（見附錄四、六，含實價已成交/另掛線索）；每塊附實價、租金、都更三項查證。', NOTE)]
story += [Paragraph('五軌都更正本＝1110A（共同任務，11-10 版，地段號＋更新地區圈選）；新增標的件以同一管線補查。', NOTE)]
story += [Paragraph('每塊標的除開價外，附「實價核對」與「租金行情」兩欄：', NOTE)]
story += [Paragraph(
    '▌實價核對：取至 80 公尺內、近三年、權狀面積 ±30%、同建物形態、同樓層帶的實價登錄案例（內政部成交異常篩選：均價±50%／一樓±30% 以外剔除）。'
    '括號內為案例數；「無(3年內0件)」括號附最近一例的距離、年份與面積；案例不足（<2 件符合條件）時參考價不出數。開價偏高時附「需議價空间」提示。', NOTE)]
story += [Paragraph(
    '▌租金行情：比對半徑 800 公尺內、同建物形態（公寓↔公寓、電梯↔電梯）、權狀 ±40% 的在租物件；套房類（1房）不併入 2 房以上的樣本。'
    '標「無(800m內0件)」＝該半徑內無符合條件的在租樣本。', NOTE)]
story += [Paragraph('▌都更評估（五軌，共同任務1108A）：轨道1 公告＝都更处官方「更新地区／潜力点」公告檔逐字比对；轨道2 审议＝台北市都更审议平台全记录逐字比对；'
                    '轨道3 核定＝都更核定成果比对；轨道4 潜力点＝通案性原则（45年＋临5/10米计划道路）；轨道5 个案自主＝都市更新自主都更申请资料比对。'
                    '「公告更新地区（已圈选）」为地图圈选命中；「未列入五轨资料」为查无，非保证不可能都更。', NOTE)]
def _a34():
    try:
        az = json.load(open(DATA + '/auc34_zone.json', encoding='utf-8'))
        items = az if isinstance(az, list) else az.get('items', [])
        return len({str(it.get('houseid') or it.get('id')) for it in items})
    except Exception:
        return 0
story += [Paragraph(
    f'法拍比對線（本次新增）：法拍標的以掛牌地址逐字比对＋地段號比對＋坐標距離三法比對正常售盤（共同任務1104法拍池×591在售价盘，法拍池共 {_a34()} 件）。'
    '命中者於對應標的標註「相鄰法拍開價」並附法拍成交價；「火拍線」清單（法拍中、符合本任務篩選條件者）單列第四章。'
    '另有「法拍線索」列：掛牌或建案名含投標中／競速中等字樣、經查為法院強制執行程序者，移入覆核清單（不進正文）。', NOTE)]
def tdstr(x):
    if x.get('td_missing') or (x.get('td') in (None, 0) and str(x.get('gatype') or '') in ('1', '2')):
        return '含車位單價待補'
    if x.get('td') in (None, 0):
        return '未登載'
    u = (x['price'] * 10000 / x['td']) / 10000
    return f'{u:,.0f}'
def hui(x):
    p = x.get('price') if isinstance(x, dict) else x
    if p is None:
        return '?'
    if p <= 1000:
        return f'{p:,.0f}'
    return f'{p/1000:.1f} 億' if p >= 10000 else f'{p:,.0f}'
def hdist(d):
    return f'{d/1000:.1f}km' if d >= 1000 else f'{d:.0f}m'
def case_html(cid, name, la, ln):
    c = CASES.get(str(cid))
    if not c:
        return f'實價核對：查證中（名錄比對）'
    if not c.get('rows'):
        return f'實價核對：無（80m 內近三年無可比案例{"" if c.get("w") in (None,"") or c.get("n") else "，樣本不足"}）'
    head = f'最近實價成交（80m 內·近三年同形態 {c["n"]} 筆）：' if c.get('ref') else f'最近實價成交（80m 內·近三年同形態 {c["n"]} 筆，樣本不足參考價暫不出數）：'
    rs = '；'.join(f'{r["d"]} {r["seg"]} {r["a"]}坪 {r["p"]:,.0f}萬（{r["u"]/10000:.1f}萬/坪）' + (f' {r["f"]}' if r.get('f') else '') for r in c['rows'][:3])
    return head + rs
def rent_html(cid):
    r = RENTS.get(str(cid))
    if not r:
        return '租金行情：無（800m 內同形態樣本不足）'
    if r.get('n2', 0) >= 3:
        med = r['p50'] * 10000
        return (f'租金行情：同區段同形態在租 {r["n2"]} 件 · 月租中位 {med:,.0f} 元（{r["p25"]:.1f}萬–{r["p75"]:.1f}萬）'
                f'｜2年約回收 {r["cash"]:,.0f} 萬（頭期 {r["down"]:,}＋2年月供 {r["pay"]/10000:.1f}萬×24）｜2年租金/頭期 {r["ratio"]:.2f}')
    if r.get('n', 0) >= 1:
        return f'租金行情：樣本較少（在租 {r["n"]} 件）：{r["lo"]:.1f}萬–{r["hi"]:.1f}萬/月'
    return '租金行情：無（800m 內同形態在租樣本不足）'
def _ur(x):
    c = URB.get(str(x['id']))
    if not c:
        return ''
    t = c.get('tier', '')
    for pre in ('①已核定案', '②公告更新地區', '③審議中紀錄', '④公告軌其他', '⑤皆無'):
        if t.startswith(pre):
            rest = t[len(pre):].strip('：:，、 ')
            return pre + (f'：{rest}' if rest else '')
    return t
def item_block(x, grp):
    lift = _lt(x)
    typ = '公寓（無電梯）' if grp == 'A' else '公寓・有電梯' if lift else ('華廈' if float(x.get('age') or 99) < 30 and float(x.get('qz') or 0) < 40 else '電梯華廈/大樓')
    if grp == 'S':
        typ = f"信義Ⓢ {x.get('btype') or ''}"
    td_s = '—' if x.get('td') in (None, 0) else f"{x['td']} 坪"
    bits = [f"{x['id']}" + ('【新增】' if str(x['id']) not in PREV_ALL else '') + '｜' + typ + '｜' + x['zone'],
            f"開價 {hui(x)} 萬｜每坪 {x['unit']:,.0f} 元｜每坪地價(基地含建物) {tdstr(x)}",
            f"權狀 {x['qz']} 坪｜地坪 {td_s}｜樓層 {x['floor']}｜屋齡 {x['age']} ｜電梯 {('有' if lift else '無')}",
            f"{x.get('addr') or ''}｜{x.get('district') or ''}｜{(x.get('name') or x.get('title') or '')[:40]}"]
    if x.get('pub') is not None:
        bits.append(f"公設比 {x['pub']}%（＝(權狀−主建−附建)÷權狀，掛牌頁登載推算）")
    bits.append(f"主建物＋附屬建物＋公設坪數分解：{'（掛牌頁未逐項登載）' if grp=='S' else ('（含車位登記、車位坪數未登載）' if x.get('td_missing') else '見掛牌頁登載')}｜法定空地／一樓帶院：{'有（見特殊放行／空地線索）' if x.get('special') else ('線索見掛牌備註' if x.get('yard') else '未見線索')}")
    la, ln = (x.get('latlng') or [None, None])[0], (x.get('latlng') or [None, None])[1]
    if x.get('td') and x.get('td_unit'):
        bits.insert(2, f"土地單價 {x['td_unit']:,} 元/坪")
    u = _ur(x)
    if u:
        bits.append(f'都更評估：{u}｜依 1108A 五軌')
    g = _gone(x.get('addr'))
    if g:
        bits.append('【下架】原列正文，經覆核確認已下架')
    if grp != 'S' and la and ln:
        bits.append(f"實價來源：内政部實價登錄2.0（經 toestate 實價庫比對）｜{case_html(x['id'], x.get('name') or '', la, ln)}")
        bits.append(rent_html(x['id']))
    bits.append(f"掛牌：{x.get('url') or ('https://sale.591.com.tw/home/house/detail/2/' + str(x['id']) + '.html')}")
    return Paragraph('<br/>'.join(bits), BLK)
def chapter(items, title, note, grp):
    if not items:
        return
    story.append(Paragraph(f'{title}（{len(items)} 件）', SEC))
    if note:
        story.append(Paragraph(note, NOTE))
    for x in sorted(items, key=lambda y: y.get('band_rank', y.get('band', 9))):
        story.append(item_block(x, grp))
story += [Paragraph(
    f'正文以外之剔除/下架件（含本波覆核剔除、雷剔除、特殊放行剔除、法拍剔除）逐件列於附錄，並標註剔除理由與實價/租金查證結果；共 {len(ex) + len(ex5) + len(GONE)} 件。', NOTE),
    Spacer(1, 2 * mm)]
for z, bn, items in GROUPS:
    sm = [x for x in items if x.get('small')]
    ap = [x for x in items if not x.get('small')]
    chapter(ap, f'{z}｜第 {bn} 價位帶：{hui(items[0]["price"])}–{hui(items[-1]["price"])} 萬', '同價位帶以開價排序。條件：無電梯公寓、現層 1–3 樓、≥20 坪、2 房以上、單價≤115 萬、總價≤3,000 萬。', 'A')
story += [Paragraph(f'特殊放行（{len(SPECIAL)} 件，經人工複核放行進正文）', SEC),
          Paragraph('1037031738 承德路三段（一樓含 13.46 坪法定空地・17.56 坪）；21054878（22 樓含車位 3,000 萬・「頂加」摘原文待補）；1037134312 承德路三段（17.56 坪含法定空地）；其餘見逐件備註。', NOTE)]
for x in SPECIAL:
    story.append(item_block(x, 'A'))
story += [Paragraph(f'電梯・1–3 樓（{len(ELEV)} 件）', SEC),
          Paragraph('同條件改查有電梯建築（含「1 樓加大院／車位可停 2 部」類），公設比 ≤20%、>15 坪、2 房以上、單價 ≤115 萬、總價 ≤3,000 萬；含車位價者標「含車位價・待補單價」。本波新增（11-20 覆核通過）以【新增】標註。', NOTE)]
for x in ELEV:
    story.append(item_block(x, 'B'))
story += [Paragraph(f'信義房屋Ⓢ（{len(SY)} 件）', SEC),
          Paragraph('同一規則於信義房屋（sinyi.com.tw）全量掛牌池重跑（台北市 sale 池，含非委外協賣件；Ⓢ＝協賣/委外）。面積＝建坪（權狀）；公設比、地坪單價非信義欄位（未登載）；座標與入段以信義詳情頁定位。實價與租金查證同 591 件用同一庫。', NOTE)]
for x in sorted(SY, key=lambda y: (y['grp'], y.get('price', 0))):
    story.append(item_block(x, 'S'))
auc = json.load(open(DATA + '/auc_ch.json', encoding='utf-8'))
if isinstance(auc, dict):
    auc = [dict(v, id=k) if isinstance(v, dict) else {'id': k, 'note': str(v)} for k, v in auc.items()]
_zfix(auc)
story += [Paragraph(f'法拍符合條件清單（火拍線，{len(auc)} 件）', SEC),
          Paragraph(f'法拍程序進行中、符合本任務篩選條件（地段×坪數×樓層帶×總價）之標的；底價＝法院核定拍賣最低价（未減價前）。開價與實價查證同正文格式。逐日看門狗續追（本清單＝11-13 版＋每日更新）。', NOTE)]
for x in sorted(auc, key=lambda y: y.get('band', 9)):
    story.append(item_block(x, x.get('grp', 'A')))
story += [Paragraph(f'覆核清單（待人工覆核，{len(ver)} 件）', SEC),
          Paragraph('土地持分不明、法拍線索、标题含#（同頁雷）等原因而暫不進正文者，逐件列條件與原因。', NOTE)]
story.append(Table([[Paragraph(a, COLH), Paragraph(b, COLH)] for a, b in
                    (('掛牌', '區域/坪數'), ('開價/坪單', '條件'), ('狀態', '原因'))],
                   colWidths=[40 * mm, 40 * mm, 40 * mm], style=TableStyle([('GRID', (0, 0), (-1, -1), .4, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
story.append(Spacer(1, 1.5 * mm))
for x in ver:
    cond = f"{x.get('qz')}坪｜{x.get('floor')}｜{x.get('age')}年｜電梯{'有' if _lt(x) else '無'}｜{x.get('shape') or ''}"
    st = STATUS.get(str(x['id']), '—')
    story.append(Paragraph(
        f"{x['id']}" + ('【新增】' if str(x['id']) not in PREV_ALL else '') + ('【下架】' if st == 'dead' else '') + f"｜開價 {hui(x)} 萬｜每坪 {x['unit']:,.0f}｜{x['zone']}｜{cond}<br/>"
        f"{x.get('addr') or ''}｜{(x.get('name') or x.get('title') or '')[:36]}｜掛牌 {x.get('url') or ''}<br/>"
        f"覆核原因：{x.get('why') or x.get('note') or ''}", BLK))
story += [Paragraph('附錄一、覆核／剔除件', SEC),
          Paragraph('含公設比 >20%（電梯章剔除）、單價/總價越線、坪數未達、1 房、店面、陽台外推等；共 ' + str(len(ex) + len(ex5)) + ' 件。', NOTE)]
story.append(Table([[Paragraph(a, COLH), Paragraph(b, COLH), Paragraph(c, COLH), Paragraph(d, COLH), Paragraph(e, COLH)] for a, b, c, d, e in
                    [('掛牌', '開價｜每坪｜每坪地價', '區域｜坪數｜樓層｜電梯', '主題｜地址', '排除原因')]],
                   colWidths=[19 * mm, 33 * mm, 38 * mm, 60 * mm, 30 * mm],
                   style=TableStyle([('GRID', (0, 0), (-1, -1), .4, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
story.append(Spacer(1, 1.5 * mm))
for x in ex + ex5:
    g = _gone(x.get('addr'))
    story.append(Paragraph(
        f"{x['id']}" + ('【下架】' if g else '') + f"｜{(x.get('name') or x.get('title') or x.get('topic') or '')[:40]}｜{x.get('addr') or ''}<br/>"
        f"開價 {hui(x)} 萬｜每坪 {x['unit']:,.0f}｜{x.get('qz')} 坪｜{x.get('floor')}｜電梯{'有' if _lt(x) else '無'}｜{x.get('why') or ''}", BLK))
story += [Paragraph(f'附錄二、18 坪以下（原章內小坪數，保留列示）', SEC),
          Paragraph('共 ' + str(len(SMALL)) + ' 件。', NOTE)]
for x in SMALL:
    story.append(item_block(x, 'A'))
story += [Paragraph('附錄四、覆核剔除（下架）', SEC),
          Paragraph('前版正文與覆核清單中的全部下架件（掛牌編號已作廢；含另掛編號線索者逐件標註）。', NOTE)]
story.append(Table([[Paragraph(a, COLH), Paragraph(b, COLH), Paragraph(c, COLH), Paragraph(d, COLH)] for a, b, c, d in
                    [('掛牌編號', '開價｜每坪', '區域｜坪數｜電梯', '主題｜地址')]],
                   colWidths=[22 * mm, 36 * mm, 42 * mm, 80 * mm],
                   style=TableStyle([('GRID', (0, 0), (-1, -1), .4, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP')])))
story.append(Spacer(1, 1.5 * mm))
for x in ver:
    g = _gone(x.get('addr'))
    if not g:
        continue
    rl = ''.join(f"｜另掛編號：<a href='{r['url']}'>{r['id']}</a> {r['title']}" for r in (GNMAP.get(str(x['id']), {}).get('relist') or []) if r.get('confirmed'))
    story.append(Paragraph(
        f"掛牌編號【下架】{x['id']}｜開價 {hui(x)} 萬｜每坪 {x['unit']:,.0f}｜{x.get('qz')} 坪｜電梯{'有' if _lt(x) else '無'}｜{(x.get('name') or x.get('title') or '')[:40]}｜{x.get('addr') or ''}"
        + (f"<br/>{rl}" if rl else ''), BLK))
for gg in GONE:
    if any(v.get('addr') == gg.get('addr') for v in ver):
        continue
    rl = ''.join(f"｜另掛編號：<a href='{r['url']}'>{r['id']}</a> {r['title']}" for r in (GNMAP.get(str(gg['id']), {}).get('relist') or []) if r.get('confirmed'))
    story.append(Paragraph(f"掛牌編號【下架】{gg['id']}｜{gg.get('grp','')}｜{gg.get('addr','')}" + (f"<br/>{rl}" if rl else ''), BLK))
story += [Paragraph('七、方法備註', SEC),
          Paragraph('快照＝11-20 全量重掃；覆核＝11-21 雙通道＋實價履約＋另掛編號三線；快照日至今新上架者不入本波正文（標【新增】者為 11-20 快照內、11-13 正式版以外者）。'
                    '每坪地價以掛牌登載之土地面積（地坪）計算、含建物值；地坪未登載者標「未登載」，非零非漏。'
                    '公設比＝(權狀−主建物−附屬建物)÷權狀，由 591 掛牌頁權狀分解推算；信義房屋件無該欄位（未登載）。'
                    '所有查證均標資料來源與日期；實價＝内政部實價登錄 2.0（至 2026-10 季申報件）；租金＝591 租屋網 11-21 在租盤；都更＝1108A/1110A 五軌。', NOTE)]
fn = f"{OUT}/任務5A_台北市_三區域_591×信義_{datetime.date.today():%m_%d_%Y}.pdf"
SimpleDocTemplate(fn, pagesize=A4, leftMargin=14 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
                  title=doc_title, author='Hermes 5A 11-20').build(story)
print('PDF', fn)
