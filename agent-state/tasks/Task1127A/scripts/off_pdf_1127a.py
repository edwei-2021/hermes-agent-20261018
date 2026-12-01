# -*- coding: utf-8 -*-
# 任務1127A「下架未見重掛」件 → 彙整完整資訊 PDF（Ed 11-30：要建坪/地坪/樓層等完整資訊＋原頁PDF）
# 原銷售頁多已下架(404)或ID被重複使用→原頁不可取回；本檔用各期快取重建物件卡，
# 並對「頁面仍為原物件」者標註可另用瀏覽器 render 實際頁面。
import json, os, re, datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import ParagraphStyle

D = os.path.expanduser('~/Task1127A/data/')
OUT = os.path.expanduser('~/Task1127A/任務1127A-下架未見重掛-完整資訊-%s.pdf' % datetime.date.today().isoformat())
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
F = 'STSong-Light'


def jl(p):
    try:
        return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
    except Exception:
        return []


def ld(p):
    try:
        d = json.load(open(p, encoding='utf-8'))
        return list(d.values()) if isinstance(d, dict) else d
    except Exception:
        return []


# ── 彙整各來源 ──
W = json.load(open(D + 'watch_status.json', encoding='utf-8'))
reg = {r['key']: r for r in jl(D + 'watchlist.jsonl')}
det = {str(d.get('id')): d for d in jl(D + 'det_591.jsonl')}
t5det = {}
for f in ['/home/kevin/Task5/data/t5a/det_0.jsonl', '/home/kevin/Task5/data/t5a/det_2.jsonl']:
    for d in jl(f):
        c = str(d.get('id') or '')
        if c:
            t5det.setdefault(c, d)
try:
    t5sale = ld('/home/kevin/Task5/data/t5a4/sale591_v2.json') + ld('/home/kevin/Task5/data/t5a4/sale_pool_v2.json')
except Exception:
    t5sale = []
t5sale = {str(r.get('id')): r for r in t5sale if isinstance(r, dict)}
probe = {}
for r in jl(D + 'off_probe.json') or json.load(open(D + 'off_probe.json', encoding='utf-8')):
    probe[r['key']] = r

off = [dict(g, carry=0) for g in W['off_none']] + \
      [dict(reg.get(k) or {'key': k}, carry=1) for k in W['off_carry']]
off.sort(key=lambda g: (g.get('off_since') or '', g['key']))

st_h = ParagraphStyle('h', fontName=F, fontSize=15, leading=20, spaceAfter=6)
st_sub = ParagraphStyle('s', fontName=F, fontSize=9, leading=13, textColor=colors.HexColor('#555555'))
st_card = ParagraphStyle('c', fontName=F, fontSize=9.5, leading=14)
st_ttl = ParagraphStyle('t', fontName=F, fontSize=11, leading=15, textColor=colors.HexColor('#0a5'), spaceBefore=6)


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


story = [Paragraph('任務1127A｜下架未見重掛標的物－完整資訊彙整', st_h)]
story.append(Paragraph('產製日期 %s｜中心 合江街55巷31號 1公里｜共 %s 件（新下架 %s／追蹤中舊件 %s）' % (
    datetime.date.today().isoformat(), len(off), len(W['off_none']), len(W['off_carry'])), st_sub))
story.append(Paragraph(
    '說明：這些件在当期全池比對後「未見同一標的其他刊登頁面」。原591銷售頁多已下架(404)或掛牌ID已被其他建案重複使用，'
    '原網頁無法取回；以下欄位由歷期詳情頁快取(det)、Task5 3公里池、報告檔重建。建坪未單獨快取者以權狀坪呈現；'
    '「頁狀態」欄為本期實測結果。', st_sub))
story.append(HRFlowable(width='100%', color=colors.grey))

for i, g in enumerate(off, 1):
    key = g['key']
    src, code = key.split(':', 1)
    d = det.get(code, {})
    t5 = t5det.get(code, {})
    s5 = t5sale.get(code, {})
    pr = probe.get(key, {})
    addr = d.get('addr') or t5.get('addr') or (g.get('p') or {}).get('base') or g.get('addr') or s5.get('地址') or ''
    if not addr:
        addr = g.get('addr') or ''
    floor = d.get('floor') or t5.get('floor') or (g.get('p') or {}).get('floor') or s5.get('樓層') or ''
    if isinstance(floor, int):
        floor = '%sF' % floor
    qz = d.get('qz') or t5.get('qz') or s5.get('權狀坪') or (g.get('p') or {}).get('area') or ''
    td = t5.get('td') or s5.get('土地坪') or s5.get('地坪') or ''
    build = s5.get('建坪') or t5.get('建坪') or ''
    shape = t5.get('shape') or s5.get('型態') or ''
    age = d.get('age') or t5.get('age') or s5.get('屋齡') or ''
    lay = s5.get('格局') or t5.get('格局') or ''
    car = s5.get('車位') or ''
    comm = t5.get('community') or s5.get('社区') or ''
    price = g.get('price') or t5.get('price_detail') or s5.get('總價萬') or ''
    url = g.get('url') or ('https://sale.591.com.tw/home/house/detail/2/%s.html' % code if src == '591售' else '')
    pgs = pr.get('page', '?')
    if pr.get('same_obj'):
        pg = '頁面仍在（原物件，可另開原頁）'
    elif pgs == 404:
        pg = '原頁已404下架'
    elif pgs == 200:
        pg = 'ID已被其他建案重複使用（原頁不可取回）'
    else:
        pg = '本期實測 HTTP %s' % pgs
    coord = ''
    if d.get('lat') and d.get('lng'):
        coord = '%.6f, %.6f' % (d['lat'], d['lng'])
    elif t5.get('lat') and t5.get('lng'):
        coord = '%.6f, %.6f' % (t5['lat'], t5['lng'])
    p0 = ('%s萬' % price) if price else '?'
    ttl = '%d. %s｜%s' % (i, key, esc(addr) or '(地址未快取)')
    story.append(Paragraph(ttl, st_ttl))
    rows = [
        ['總價', p0, '權狀坪', ('%s 坪' % qz) if qz else '未快取',
         '地坪', ('%s 坪' % td) if td else '未快取'],
        ['建坪', ('%s 坪' % build) if build else '未單獨快取', '樓層', floor or '未快取',
         '建物型', shape or '未快取'],
        ['格局', lay or '未快取', '車位', car or '未快取', '屋齡', str(age) or '未快取'],
        ['社區', comm or '—', '坐標', coord or '未快取', '狀態', esc(g.get('ev') or '')],
        ['首次上架', g.get('first_seen') or '?', '下架日', g.get('off_since') or '?',
         '追蹤', '舊件' if g.get('carry') else '本期'],
    ]
    tbl = Table([[Paragraph(esc(str(c)), st_card) for c in r] for r in rows], colWidths=[16 * mm, 34 * mm, 16 * mm, 34 * mm, 16 * mm, 30 * mm])
    tbl.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f4f4f4')),
        ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#f4f4f4')),
        ('BACKGROUND', (4, 0), (4, -1), colors.HexColor('#f4f4f4')),
    ]))
    story.append(tbl)
    info = '頁狀態：%s' % pg
    if url:
        info += '｜原網址 <link href="%s" color="#1155cc"><u>%s</u></link>' % (url, url)
    story.append(Paragraph(info, st_card))
    story.append(Spacer(1, 4))
    if i % 1 == 0:
        pass

doc = SimpleDocTemplate(OUT, pagesize=A4, topMargin=14 * mm, bottomMargin=14 * mm,
                        leftMargin=12 * mm, rightMargin=12 * mm)
doc.build(story)
print('PDF', OUT, '件', len(off))
