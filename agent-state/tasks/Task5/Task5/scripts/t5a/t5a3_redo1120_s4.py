# 5A redo 1120 — S4：報告 PDF（reportlab，CJK CID 字型）
import json, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak
pdfmetrics.registerFont(UnicodeCIDFont('HeiseiMin-W3'))
pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
F, FB = 'HeiseiMin-W3', 'HeiseiKakuGo-W5'
B = os.path.expanduser('~/Task5/data/t5a')
OUT = os.path.expanduser('~/HousePurchase/任務5A-台北市-六區低價公寓與低公設電梯-1120重跑-2026-11-20.pdf')
F_ = json.load(open(f'{B}/redo1120_final.json'))
def st(n, sz, lead, fn=F, c=colors.black, sb=0, sa=0):
    return ParagraphStyle(n, fontName=fn, fontSize=sz, leading=lead, textColor=c, spaceBefore=sb, spaceAfter=sa, alignment=TA_LEFT)
s_t = st('t', 17, 22, FB, sb=4); s_sub = st('sub', 9, 13, c=colors.HexColor('#555555'))
s_c = st('c', 13, 18, FB, colors.HexColor('#0b3d91'), sb=10, sa=4)
s_n = st('n', 8.5, 12.5, c=colors.HexColor('#444444'))
s_i = st('i', 9.3, 13.2); s_x = st('x', 8.2, 11.5, c=colors.HexColor('#666666'))
def esc(s): return str(s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def uy(u):
    return f'{u:,.0f}' if u and u > 30000 else (f'{u*10000:,.0f}' if u else '—')
def item(x, tag=''):
    bits = [f"<b>{esc(x['addr'])}</b>〔{esc(x['sec'])}〕{tag}",
            f"{esc(x['floor'])}｜{esc(x['room'])}｜屋齡{esc(x['age'])}｜{esc(x['shape'])}" if x.get('shape') else f"{esc(x['floor'])}｜{esc(x['room'])}｜屋齡{esc(x['age'])}"]
    p = f"總價 <b>{x['price']:,.0f}萬</b>｜權狀 {x['qz']}坪｜單價 {uy(x['unit'])} 元/坪"
    if x.get('pub') is not None: p += f"｜公設比 {x['pub']}%"
    if x.get('nospec'): p += '｜公設比無資料'
    if x.get('rent'): p += f"｜附近套房租金約 {x['rent']:,.0f} 元/月"
    st_ = [Paragraph('　'.join(bits), s_i), Paragraph('　'.join(p.split('　')), s_x)]
    st_.append(Paragraph(esc(x['title'])[:44], s_x))
    st_.append(Paragraph(f"591 {x['url']}", st('u', 7.2, 10, c=colors.HexColor('#8a8a8a'))))
    return st_
story = [Paragraph('任務5A｜台北市六區 低樓層公寓＋低公設電梯（11-20 全量重跑）', s_t),
         Paragraph('資料日 2026-11-20（591 快照 11-20 比對 11-13）；租金參考 11-16 租盤池；比較與口徑依 Ed v6.1 定案', s_sub),
         Paragraph('口徑：六區（中山松山大安中正信義大同）；A＝無電梯公寓・現層1-3樓・≥20坪・總價≤3000萬・≤115萬/坪；B＝電梯型（華廈/電梯大樓/電梯公寓）・>15坪・2房以上・≤115萬/坪，章內公設比≤20%（>20% 移附錄二）。【新】＝11-13 後新掛。', s_n),
         Paragraph('掃描來源（Ed 11-19）：591＋信義房屋雙源；信義掛牌列於附錄四⑧。', s_n),
         Paragraph(f"狀態統計：A章 {F_['stat']['A_keep']} 續存＋{F_['stat']['A_new']} 新掛＝{len(F_['A'])}｜B章 {F_['stat']['B_keep']} 續存＋{F_['stat']['B_new_ok']} 新掛＝{len(F_['B'])}｜下架 {F_['stat']['gone']}｜新掛惟7日內已下架 {F_['stat'].get('new_gone7d', 0)}（不列）｜剔除 {F_['stat']['B_cut']}｜漲破線 {F_['stat']['over']}｜信義⑧ {F_['stat']['SY']}", s_n),
         Spacer(1, 4)]
def chapter(name, lst):
    story.append(Paragraph(name, s_c))
    story.append(HRFlowable(width='100%', thickness=0.6, color=colors.HexColor('#0b3d91')))
    lst = sorted(lst, key=lambda x: (x['sec'], x['unit'] or 9e9))
    for k, x in enumerate(lst, 1):
        for fl in item(x, f"〔{x['chap']}·{k}〕" + ('【新】' if x.get('new') else '')):
            story.append(fl)
        story.append(Spacer(1, 3))
chapter(f"第一章｜無電梯公寓 1-3樓（{len(F_['A'])} 件）", F_['A'])
chapter(f"第二章｜電梯型・公設比≤20%（{len(F_['B'])} 件）", F_['B'])
story.append(PageBreak())
story.append(Paragraph(f"附錄一｜下架覆核（{len(F_['gone'])} 件）", s_c))
story.append(Paragraph('v6.1 覆核：下架不等於成交；先查同路段另掛線索（同巷內疑似＝線索，成交與否以實登為準）。', s_n))
for g in F_['gone']:
    rl = '；池內同路段線索：' + '、'.join(g['relist']) if g['relist'] else ''
    story.append(Paragraph(f"{g['chap']}｜{esc(g['sec'])} {esc(g['addr'])}｜591 {g['id']} 已下架{rl}", s_x))
story.append(Paragraph(f"附錄二｜電梯候選剔除（{len(F_['B_cut'])} 件：公設比>20% 或無資料/待補）", s_c))
for x in sorted(F_['B_cut'], key=lambda v: (v.get('pub') or 0)):
    story.append(Paragraph(f"{esc(x['sec'])} {esc(x['addr'])}｜{x['price']:,.0f}萬 {x['qz']}坪｜" + (f"公設比 {x['pub']}%" if x.get('pub') is not None else x.get('cut', '')), s_x))
if F_['over']:
    story.append(Paragraph(f"附錄三｜漲破 115萬/坪 或 3000萬（{len(F_['over'])} 件）", s_c))
    for x in F_['over']:
        story.append(Paragraph(f"{esc(x['sec'])} {esc(x['addr'])}｜{x['price']:,.0f}萬 {x['qz']}坪 單價 {uy(x['unit'])}", s_x))
story.append(Paragraph(f"附錄四⑧｜信義房屋掛牌對照・六區 ≤3000萬 ≤115萬/坪（{len(F_['SY'])} 件）", s_c))
story.append(Paragraph('此為信義全掛牌同條件篩選，未逐件覆核電梯/樓層，僅供雙源對照（591 缺件線索）。', s_n))
tdata = [['區域', '地址', '總價', '建坪', '備註(掛牌標題)']]
for x in F_['SY'][:400]:
    tdata.append([x['sec'], esc(x['addr'])[:22], f"{x['price']}萬", str(x['ping']), esc(x['title'])[:20]])
tb = Table(tdata, colWidths=[16*mm, 52*mm, 16*mm, 14*mm, 52*mm], repeatRows=1)
tb.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), F, 7.3), ('FONT', (0, 0), (-1, 0), FB, 8),
                        ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#cccccc')),
                        ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
story.append(tb)
story.append(Spacer(1, 6))
story.append(Paragraph('備註：租金為 11-16 附近整層/套房租盤參考（非本案實收）；公設比＝權狀坪扣主物件+附屬建物差值推算，無資料者標記。新掛件未经逐件電話覆核，出價前請以權狀與實登複驗。', s_n))
def foot(c, d):
    c.setFont(F, 7); c.setFillColor(colors.HexColor('#999999'))
    c.drawCentredString(A4[0]/2, 10*mm, f'任務5A 1120重跑・2026-11-20・第 {c.getPageNumber()} 頁')
SimpleDocTemplate(OUT, pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=13*mm, bottomMargin=15*mm,
                  title='任務5A 1120重跑').build(story, onFirstPage=foot, onLaterPages=foot)
print('PDF', OUT)
