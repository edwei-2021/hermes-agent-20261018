# 任務5A 步驟6：PDF（比照 3D 格式：排序清單＋每件附近實價＋租賃）
import json, os, datetime as dt
B = os.path.expanduser('~/Task5/data/t5a')
ITEMS = json.load(open(B + '/final.json'))
CASES = json.load(open(B + '/cases.json')) if os.path.exists(B + '/cases.json') else {}
RENTS = json.load(open(B + '/rents.json')) if os.path.exists(B + '/rents.json') else {}
AUD = json.load(open(B + '/audit.json'))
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
st_band = ParagraphStyle('h', fontName='MSJH-B', fontSize=10, leading=14, spaceBefore=9, textColor=HexColor('#8a1f1f'))
st_item = ParagraphStyle('i', fontName='MSJH-B', fontSize=9.5, leading=13.5, spaceBefore=7)
st_body = ParagraphStyle('b', fontName='MSJH', fontSize=9, leading=13, leftIndent=14)
st_ref = ParagraphStyle('r', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#3a5570'))
st_rh = ParagraphStyle('rh', parent=st_ref, leftIndent=14, fontName='MSJH-B')
st_rent = ParagraphStyle('q', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#6b4a12'))
st_url = ParagraphStyle('u', fontName='MSJH', fontSize=8, leading=11, leftIndent=14, textColor=HexColor('#1a66cc'))


def esc(s):
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (s or '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def ptime(t):
    if not t:
        return ''
    return dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d')


story = [Paragraph(f'任務5A｜台北市 三個指定座標區域內｜公寓（無電梯）｜總價 3,000 萬內｜共 {len(ITEMS)} 件', st_title),
         Paragraph(f'日期 {today}｜591 正常銷售（非法拍）｜代碼與網址可直接點擊開啟 591', st_sub), Spacer(1, 6)]
notes = [
    '【排序】全部依平均每坪價格由低到高排列；相鄰兩件每坪價差 3 萬元以內者連鎖歸入同一帶（Band），同帶內改以總價由低到高。',
    '【範圍】以你給定的三個座標區域為唯一圈選依據：第1區域（四頂點多邊形，北緯25.0315~25.0667／東經121.5147~121.5683，西邊為斜線）、第2區域（25.0256~25.0315／121.5192~121.5375）、第3區域（三頂點三角形 25.0267,121.5221／25.0246,121.5529／25.0113,121.5372）。每件以 591 詳情頁實際座標 pinpoint 判定（無座標者以 DoorDB 門牌級定位補，該件標註定位方式），不以行政區中心近似。',
    '【公寓定義】591 建物形態＝公寓；詳情頁覆核：電梯大樓／華廈／透天厝等誤標者一律排除（591 列表層不提供形態欄位，100% 進詳情頁覆核，排除件全數留帳）。',
    '【價格與坪數】掛牌總價 ≤3,000 萬；每坪＝總價÷權狀坪數（權狀坪數以 591 詳情頁 hid_area 為正典，不用列表頁使用坪）。',
    '【主要指標】每件列三個主要指標：總價、每坪（＝總價÷權狀坪數）、每坪土地（＝總價÷持有土地坪數）。持有土地面積為 591 詳情頁登錄之「土地（持分）坪數」，逐件特別標出；未登錄土地持分者標註「未列持分」且不計算每坪土地。',
    '【實價參考】每帶前 30 名（帶內總價最低起算）附方圓 2 公里內、3 年內、同型「公寓」實價登錄最高 3 件與其中位單價；掛牌比＝掛牌總價÷（附近同型中位單價×權狀坪數），小於 1 代表掛牌低於附近成交水準。無足量同型成交者不列比率；其餘件標「對照未附（僅列每帶前 30 名）」。',
    '【租賃參考】同前 30 名範圍：內政部實登租賃（ToEstate 引擎）附近同坪數「整層住家」近 2 年成交：中位月租與 p25~p75 區間、取樣半徑與件數。',
    '【去重】同一標的多仲介複掛以「行政區＋地址＋價格＋坪數」合併留一件，複掛代碼列於備註。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

cur_band = 0
for x in ITEMS:
    if x['band'] != cur_band:
        cur_band = x['band']
        n_in = sum(1 for y in ITEMS if y['band'] == cur_band)
        lo = min(y['unit'] for y in ITEMS if y['band'] == cur_band)
        hi = max(y['unit'] for y in ITEMS if y['band'] == cur_band)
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

out = os.path.expanduser(f'~/HousePurchase/任務5A-台北市-三區域公寓-3000萬內-{len(ITEMS)}件-{today}.pdf')
os.makedirs(os.path.dirname(out), exist_ok=True)
doc = SimpleDocTemplate(out, pagesize=A4, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
                        leftMargin=1.2 * cm, rightMargin=1.2 * cm)
doc.build(story)
print('PDF:', out)
