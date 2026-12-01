# 任務5A 步驟6（v2 四章）：主清單／法拍進行中／查證清單／排除附錄
import json, os, datetime as dt
B = os.path.expanduser('~/Task5/data/t5a')
MAIN = json.load(open(B + '/main.json'))
VERIFY = json.load(open(B + '/verify.json'))
AUC = json.load(open(B + '/auc_ch.json'))
EXCL = json.load(open(B + '/excluded.json'))
CASES = json.load(open(B + '/cases.json')) if os.path.exists(B + '/cases.json') else {}
RENTS = json.load(open(B + '/rents.json')) if os.path.exists(B + '/rents.json') else {}
today = dt.date.today().isoformat()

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
st_chap = ParagraphStyle('c', fontName='MSJH-B', fontSize=12.5, leading=17, spaceBefore=14, spaceAfter=4, textColor=HexColor('#1a3c6e'))
st_band = ParagraphStyle('h', fontName='MSJH-B', fontSize=10, leading=14, spaceBefore=9, textColor=HexColor('#8a1f1f'))
st_item = ParagraphStyle('i', fontName='MSJH-B', fontSize=9.5, leading=13.5, spaceBefore=7)
st_body = ParagraphStyle('b', fontName='MSJH', fontSize=9, leading=13, leftIndent=14)
st_ref = ParagraphStyle('r', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#3a5570'))
st_rh = ParagraphStyle('rh', parent=st_ref, leftIndent=14, fontName='MSJH-B')
st_rent = ParagraphStyle('q', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#6b4a12'))
st_url = ParagraphStyle('u', fontName='MSJH', fontSize=8, leading=11, leftIndent=14, textColor=HexColor('#1a66cc'))
st_ex = ParagraphStyle('x', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=10, textColor=HexColor('#666666'))


def esc(s):
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (s or '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def ptime(t):
    return dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d') if t else ''


story = [Paragraph(f'任務5A｜台北市 三個指定座標區域｜公寓（無電梯・≥2房・完整產權）｜總價 3,000 萬內｜主清單 {len(MAIN)} 件', st_title),
         Paragraph(f'日期 {today}｜591 正常銷售｜代碼與網址可直接點擊開啟 591｜本版為產權全數覆核後重製版', st_sub), Spacer(1, 6)]
notes = [
    '【本版變更】依你連續點名的瑕疵件（法拍、地上權、賣1/2產權、停車位、套房、假pin），對原 261 件全量重跑五層稽核：① 標題＋ broker 描述關鍵字掃（地上權/法拍/持分/1-2產權等 33 件命中）② 格局覆核（≥2房硬性，1房套房 18 件排除）③ 法拍在售案號庫同巷碰撞＋產權範圍查公告 ④ 未登土地持分 68 件逐件 Google 搜尋案件級查證 ⑤ pin 誠實性（地址定位與 591 地圖 pin 距離 >2km 者以實際地址重圈）。',
    '【三軌交付】第一章主清單：土地持分已登記＋無產權疑慮線索＋≥2房＋pin 誠實。第二章法拍進行中：查證屬法拍、仍在拍賣程序且產權全部者（你的規則：仍可列，另章說明）。第三章查證清單：未登土地持分且查無法拍命中、或 591 未登格局者——可看但持分/格局待親查。排除附錄：全部剔除件與原因，號碼一律作廢不重用。',
    '【排序】主清單依平均每坪價格低到高；相鄰每坪差 3 萬元內連鎖成帶，帶內依總價低到高。',
    '【範圍】三個座標區域為唯一圈選依據（第1區域 25.0315~25.0667/121.5147~121.5683 西邊斜線、第2區域 25.0256~25.0315/121.5192~121.5375、第3區域三角形 25.0267,121.5221/25.0246,121.5529/25.0113,121.5372）。以詳情頁 pin 判定；pin 與登記地址定位差 >2km 者經反查路名覆核（假 pin 件已排除）。',
    '【主要指標】總價、每坪（總價÷權狀坪數）、每坪土地（總價÷持有土地坪數）。土地持分以 591 詳情頁登記值为准。',
    '【實價與租賃對照】每帶前 30 名（帶內總價最低起算）附附近 2 公里、3 年內、同型公寓實價登錄最高 3 件與中位單價、掛牌比；以及內政部實登租賃（整層住家、近 2 年）中位月租與 p25~p75。其餘件標「對照未附（僅列每帶前 30 名）」。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

# ── 第一章 主清單
story.append(Paragraph(f'第一章｜主清單（{len(MAIN)} 件）', st_chap))
cur_band = 0
for x in MAIN:
    if x['band'] != cur_band:
        cur_band = x['band']
        n_in = sum(1 for y in MAIN if y['band'] == cur_band)
        lo = min(y['unit'] for y in MAIN if y['band'] == cur_band)
        hi = max(y['unit'] for y in MAIN if y['band'] == cur_band)
        story.append(Paragraph(f'Band {cur_band}（每坪 {lo:,} ~ {hi:,} 元，共 {n_in} 件，帶內依總價排序）', st_band))
    cid = str(x['id'])
    zone = '＋'.join(z.replace('第', '').replace('區域', '') for z in x['zones'])
    age = esc(str(x.get('age') or '')).replace('屋齡', '')
    head = (f"5A-{x.get('num', x['id'])}｜{x['price']:,.0f} 萬｜每坪 {x['unit']:,} 元｜"
            + (f"每坪土地 {x['td_unit']:,} 元（持有土地 {x['td']} 坪）" if x.get('td') else '每坪土地 —（未列持分）')
            + f"｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}")
    para = [Paragraph(head, st_item),
            Paragraph(f"樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {age}｜區域：第{zone}區域｜定位：{x['geolv']}"
                      + (f"｜掛牌日 {ptime(x.get('posttime'))}" if x.get('posttime') else '')
                      + (f"｜複掛：{'、'.join(str(i) for i in x['dup_ids'])}" if x.get('dup_ids') else ''),
                      st_body)]
    cs = CASES.get(cid) or {}
    comps = (cs.get('comps') or [])[:3]
    if comps:
        para.append(Paragraph('附近實價登錄（2km 內同型公寓・3 年內）：', st_rh))
        for c in comps:
            para.append(Paragraph(
                f"{c['date']}｜{c['w']:,} 萬（{c['up']} 萬/坪・{c['qz']} 坪）｜{esc(c['addr'])}｜{c['floor']} 樓・屋齡約 {c['age']} 年・距 {c['dist']} m", st_ref))
        if cs.get('med_up'):
            para.append(Paragraph(f"附近同型中位 {cs['med_up']} 萬/坪｜掛牌比 {cs.get('ratio')}", st_ref))
    else:
        para.append(Paragraph('附近 2km 內無足量同型公寓實價成交（不列比率）' if cid in CASES else
                              '對照未附（僅列每帶前 30 名）', st_ref))
    r = RENTS.get(cid) or {}
    if r.get('n'):
        para.append(Paragraph(
            f"租賃參考（{esc(str(r.get('group') or '整層住家'))}・近2年 {r['n']} 件・半徑 {round((r.get('radius') or 0))} m）：月租中位 {r['median']:,} 元（p25 {r['p25']:,} ~ p75 {r['p75']:,}）"
            + (f"｜行政區同類中位 {r['town_median']:,} 元" if r.get('town_median') else ''), st_rent))
    para.append(Paragraph(f'<link href="{x["url"]}">{x["id"]}（591 開啟）</link>', st_url))
    story.append(KeepTogether(para))

# ── 第二章 法拍進行中
story.append(Paragraph(f'第二章｜法拍進行中（{len(AUC)} 件）——查證屬法拍、仍在拍賣程序且產權全部', st_chap))
for cid, a in AUC.items():
    x = next((y for y in json.load(open(B + '/final.json')) if str(y['id']) == cid), None)
    para = [Paragraph(f"5A-{cid}｜{x['price']:,.0f} 萬｜每坪 {x['unit']:,} 元｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}" if x else f'5A-{cid}', st_item),
            Paragraph(f"法拍案號：{esc(a['case'])}｜{a['round']}｜開標日 {a['bid_date']}｜底價 {a['floor_price']}", st_body),
            Paragraph(f"拍賣標的：{esc(a['target'])}｜產權：{a['own']}｜{a['deliver']}", st_body),
            Paragraph(f"說明：{esc(a['note'])}", st_body)]
    if x:
        para.append(Paragraph(f'<link href="{x["url"]}">{cid}（591 開啟）</link>', st_url))
    story.append(KeepTogether(para))

# ── 第三章 查證清單
story.append(Paragraph(f'第三章｜查證清單（{len(VERIFY)} 件）——可參考但條件未完整，逐件附查證結論', st_chap))
story.append(Paragraph('這些件在 591 未登土地持分（經 Google 案件級搜尋查無法拍命中），或未登格局（無法確認≥2房）。掛牌價格可作行情參考，但購入前須調實登/地籍確認持分與格局。', st_note))
for x in VERIFY:
    head = (f"5A-{x.get('num', x['id'])}｜{x['price']:,.0f} 萬｜每坪 {x['unit']:,} 元｜權狀 {x['qz']} 坪｜"
            f"{esc(x['district'])} {esc(x['addr'])}")
    para = [Paragraph(head, st_item),
            Paragraph(f"查證：{esc(x['vwhy'])}｜樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {esc(str(x.get('age') or ''))}", st_body)]
    para.append(Paragraph(f'<link href="{x["url"]}">{x["id"]}（591 開啟）</link>', st_url))
    story.append(KeepTogether(para))

# ── 附錄 排除清單
story.append(Paragraph(f'附錄｜排除清單（{len(EXCL)} 件）——號碼一律作廢', st_chap))
for e in EXCL:
    story.append(Paragraph(f"5A-{e['id']}｜{esc(e['addr'])}｜排除原因：{esc(e['why'])}", st_ex))

out = os.path.expanduser(f'~/HousePurchase/任務5A-台北市-三區域公寓-產權覆核版-{len(MAIN)}件-{today}.pdf')
os.makedirs(os.path.dirname(out), exist_ok=True)
doc = SimpleDocTemplate(out, pagesize=A4, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
                        leftMargin=1.2 * cm, rightMargin=1.2 * cm)
doc.build(story)
print('PDF:', out)
