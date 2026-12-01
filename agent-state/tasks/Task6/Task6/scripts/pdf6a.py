# 任務6A PDF：北市捷運800m內、恰好四樓公寓四樓、刊登原文載明頂加/鼎佳
import json, os, re
from datetime import date
from collections import defaultdict
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle

FN = '/mnt/c/Windows/Fonts'
pdfmetrics.registerFont(TTFont('MSJH', f'{FN}/msjh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSJH-B', f'{FN}/msjhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('MSJH', normal='MSJH', bold='MSJH-B', italic='MSJH', boldItalic='MSJH-B')

D = os.path.expanduser('~/Task6')
d = json.load(open(f'{D}/data/6a/filter6a.json'))
rows = [k for k in d['rows'] if k.get('dist') is not None and k['dist'] <= 800]
units = {}
for uk, ids in d['units'].items():
    rs = sorted((k for k in rows if k['id'] in ids), key=lambda x: x['dist'])
    r0 = dict(rs[0])
    r0['n_list'] = len(rs)
    if any(x['kw_strong'] for x in rs):
        s0 = next(x for x in rs if x['kw_strong'])
        r0['kw_strong'] = True
        r0['id'], r0['kw'] = s0['id'], s0['kw']
    units[uk] = r0
U = sorted(units.values(), key=lambda x: ((not x['kw_strong']), x['dist']))
by_station = defaultdict(list)
for k in U:
    by_station[k['station']].append(k)
TODAY = date.today().isoformat()
OUT = f'{D}/任務6A-台北市-捷運800m頂加四樓公寓-{TODAY}.pdf'

def clean(t):
    t = re.sub(r'[^\u0000-\uffff]', '', (t or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def esc(t):
    return clean(t)

def P(size=9, col='#000000', align=0, sa=1.2, li=0, bold=False, leading=None):
    return ParagraphStyle('s', fontName='MSJH-B' if bold else 'MSJH', fontSize=size,
                          leading=leading or size * 1.38, textColor=colors.HexColor(col),
                          alignment=align, spaceAfter=sa * mm, leftIndent=li)

def para(t, sz=9, col='#000000', sa=1.2, li=0, bold=False):
    return Paragraph(t, P(sz, col, 0, sa, li, bold))

def entry(k):
    url = f"https://sale.591.com.tw/home/house/detail/2/{k['id']}.html"
    kw = esc(k['kw'])
    lines = []
    tag = '' if k['kw_strong'] else '<font color="#b26a00">【仅一般「加蓋」措辭】</font> '
    head = f"<b>{k['id']}｜{esc(k.get('addr') or k.get('address') or '')}</b>{tag}"
    if k.get('community'):
        head += f"（{esc(k['community'])}）"
    lines.append(head)
    lines.append(f"權狀 {k['qz']} 坪｜總價 {k['price']} 萬｜每坪 {k['unit']} 萬｜{k['wfloor']}F/{k['wallfloor']}F"
                 + (f"｜同地址掛牌 {k['n_list']} 件" if k['n_list'] > 1 else '')
                 + (f"｜<font color=\"#888888\">{k['geo_method']}</font>" if '巷平均' in k.get('geo_method', '') or '巷內' in k.get('geo_method', '') else ''))
    lines.append(f"<font color=\"#c62828\">頂加原文措辭</font>：「{kw[:110]}{'…' if len(kw) > 110 else ''}」")
    s2 = f"；次近 {k['station2']} {int(k['dist2'])} m" if k.get('station2') and k['dist2'] and k['dist2'] <= 2000 else ''
    lines.append(f"最近捷運：<b>{k['station']}站 直線 {int(k['dist'])} m</b>{s2}")
    lines.append(f'<link href="{url}" color="#1565c0"><u>{url}</u></link>')
    return lines

story = [
    para(f'<b>任務6A｜台北市「恰好四樓公寓的四樓＋有頂加」距最近捷運站 ≤800 公尺</b>', 14, '#000000', 3, bold=True),
    para(f'產出日期：{TODAY}｜來源：591 正常銷售房源（非法拍），全北市12區現掃 {d["stats"].get("scanned","?")} 件、逐一開詳情頁驗證', 9, '#555555', 1),
    para(f'收錄：無電梯公寓、總樓層恰好4樓、本物件在4樓、標題或賣方說明載明頂加/鼎加/鼎佳/頂佳/頂家/頂層加蓋措辭、物件實際座標至最近捷運站直線 ≤800 m。'
         f'共 <b>{len(U)} 個物件</b>（掛牌 {len(rows)} 件，同址重複刊登已標記）；其中 {sum(1 for u in U if u["kw_strong"])} 件為明確頂加/鼎佳系措辭，'
         f'{sum(1 for u in U if not u["kw_strong"])} 件僅一般「加蓋」措辭（橙色標記，請人工複核）。', 9.5, '#333333', 1.5),
    para('判定口徑：①建物型態＝公寓、詳情頁樓層=4F/共4F。②頂加措辭以刊登原文摘錄，不排除增建合法性疑慮（違建風險自負）。'
         '③捷運站=紅/綠/橘/藍線＋貓空纜車（含2026-08-30通車之R01廣慈/奉天宮站）；排除文湖線與機場捷運。'
         '④距離=物件座標（591詳情頁定位；與地址巷弄定位差>1.2km者改採巷平均並標記）至車站直線。⑤無座標者以巷弄 centroid 補，取不到者排除並註記。⑥權狀坪數 ≥18 坪（<18 坪已依指示剔除）。', 8.5, '#666666', 3),
]
for st in sorted(by_station, key=lambda s: -len(by_station[s])):
    grp = by_station[st]
    story.append(para(f'{st}站（{len(grp)} 件）', 11, '#0d47a1', 1.5, bold=True))
    for k in grp:
        for ln in entry(k):
            story.append(para(ln, 9, '#222222', 0.5 if ln != entry(k)[-1] else 2.2, 4))

def deco(c, doc):
    c.saveState()
    c.setFont('MSJH', 7.5)
    c.setFillColor(colors.HexColor('#999999'))
    c.drawString(15 * mm, 9 * mm, f'任務6A｜591現掃 {TODAY}｜共 {len(U)} 物件')
    c.drawRightString(A4[0] - 15 * mm, 9 * mm, f'頁 {doc.page}')
    c.restoreState()

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm)
doc.addPageTemplates([PageTemplate(id='p', frames=[Frame(15 * mm, 12 * mm, A4[0] - 30 * mm, A4[1] - 26 * mm, id='f')], onPage=deco)])
doc.build(story)
print('PDF_DONE', OUT, len(U))
