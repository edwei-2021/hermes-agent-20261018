# 任務6A PDF：泰順街50巷29號3樓為圓心・3km 相似公寓（在售/實價3年/出租/套房）
import json, os, sys, statistics, datetime as dt
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_yuan, selfcheck_units
B = os.path.expanduser('~/Task6A/data/t6a')
FIN = json.load(open(B + '/final_6a_1113.json', encoding='utf-8'))
LVR = json.load(open(B + '/lvr_6a.json', encoding='utf-8'))
C0 = json.load(open(B + '/center.json', encoding='utf-8'))
SALE, RENT, SUITE = FIN['sale'], FIN['rent'], FIN['suite']
sale_units = [x['unit'] for x in SALE if x.get('unit')]
selfcheck_units(SALE)  # 渲染前硬斷言：每坪單價 5萬~300萬 元/坪，失敗即中止出報
today = dt.date.today().isoformat()

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

FN = '/mnt/c/Windows/Fonts'
pdfmetrics.registerFont(TTFont('MSJH', f'{FN}/msjh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSJH-B', f'{FN}/msjhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('MSJH', normal='MSJH', bold='MSJH-B')

st_title = ParagraphStyle('t', fontName='MSJH-B', fontSize=14, leading=20, spaceAfter=2)
st_sub = ParagraphStyle('s', fontName='MSJH', fontSize=8.5, leading=13, textColor=HexColor('#555555'))
st_chap = ParagraphStyle('c', fontName='MSJH-B', fontSize=12.5, leading=17, spaceBefore=14, spaceAfter=4, textColor=HexColor('#1a3c6e'))
st_band = ParagraphStyle('h', fontName='MSJH-B', fontSize=10, leading=14, spaceBefore=9, textColor=HexColor('#8a1f1f'))
st_item = ParagraphStyle('i', fontName='MSJH-B', fontSize=9.3, leading=13, spaceBefore=6)
st_body = ParagraphStyle('b', fontName='MSJH', fontSize=9, leading=12.5, leftIndent=14)
st_line = ParagraphStyle('l', fontName='MSJH', fontSize=8.3, leading=11.8, leftIndent=12)
st_rent = ParagraphStyle('q', fontName='MSJH', fontSize=8.3, leading=11.8, leftIndent=12, textColor=HexColor('#6b4a12'))
st_url = ParagraphStyle('u', fontName='MSJH', fontSize=8, leading=11, leftIndent=24, textColor=HexColor('#1a66cc'))

def esc(s):
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (str(s) if s is not None else '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

CN = {'零':'0','一':'1','二':'2','三':'3','四':'4','五':'5','六':'6','七':'7','八':'8','九':'9','十':'10'}
def cn2num(s):
    s = s or ''
    if '十' in s:
        a, _, b = s.partition('十')
        v = (CN.get(a, '1') if a else '1')
        return int(v) * 10 + (int(CN[b]) if b and b in CN else 0)
    return int(''.join(CN.get(c, c) for c in s)) if s else None

def floor_disp(r, fl):  # 實登「三層，陽臺」→ 3樓
    s = (r.split('，')[0] if (r := fl or '') else '')
    import re
    m = re.match(r'([零一二三四五六七八九十]+)層', s)
    if m:
        n = cn2num(m.group(1))
        return f"{n}樓" if n is not None else esc(s)
    return esc(s)

story = []
add = story.append
# 主題（掛牌頁標題）映射：正典＝11-12 全量掃描原始池（sale 以 houseid、rent/suite 以 id）
TS, TR = {}, {}
for _fn in ('台北市_sale_6A.jsonl', '台北市_sale_6A1113.jsonl'):
  for ln in open(B + '/' + _fn, encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('houseid') and r.get('title'): TS[str(r['houseid'])] = r['title'].strip()
    except Exception: pass
for _fn in ('台北市_rent_6A.jsonl', '台北市_rent_6A1113.jsonl'):
  for ln in open(B + '/' + _fn, encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('id') and r.get('title'): TR[str(r['id'])] = r['title'].strip()
    except Exception: pass
cr = json.load(open(B + '/center_row_6a.json', encoding='utf-8'))
TS[str(cr['id'])] = cr['title']
def title_of(x, pool):
    return pool.get(str(x['id']), '')
add(Paragraph(f'任務6A・台北市大安區泰順街50巷29號3樓（591代碼 21207819）方圆3公里 相似公寓比較報告（11-13 重跑・篩選版）', st_title))
add(Paragraph('【本版篩選（Ed 11-13 指示）】① 銷售中：總價超過 3,700 萬或低於 1,200 萬者排除。② 銷售中／出租中之公寓：權狀坪數低於 15 坪或高於 40 坪者排除。③ 套房出租：坪數高於 10 坪者排除。實價登錄章為歷史成交對照，不另設篩選。中心件 21207819（2,780 萬／24.07 坪）通過全部篩選、仍為有效掛牌（有效期 2027-01-05，11-13 掛牌頁確認非成交）。', st_sub))
add(Paragraph(f'出報日 {today}｜圓心座標 {C0["lat"]}, {C0["lng"]}（門牌庫＋591釘選交叉驗證，誤差約18m）', st_sub))
add(Paragraph('比對基準：相似＝591建物型態「公寓」、格局≥2房（法拍、車位、使用權、半產權已排除）；距離＝591掛牌座標至中心直線；每坪單價以權狀坪數計（元/坪欄已標註單位）。', st_sub))
add(Paragraph('中心件現況：2,780萬（有議價空間）・115.5萬/坪・權狀24.07坪・土地持分8.66坪・3F/4F・54年・4房4衛・坐北朝南・有效期 2027-01-05（11-13 掛牌頁即時渲染查證，非成交、正常在售）。', st_sub))
add(HRFlowable(width='100%', color=HexColor('#999999')))

# ---------- 第一章 在售 ----------
# 編號＝591 完整代碼（Ed 11-13 改版：不用流水號）；顯示序「距離近→遠」；主題＝掛牌頁標題。
sale_disp = sorted(SALE, key=lambda x: (x.get('dgeo') is None, x.get('dgeo') or 0, x.get('price') or 0))
add(Paragraph(f'第一章・3公里內 正在銷售之相似公寓（共 {len(SALE)} 件，依距離由近到遠；編號＝591 完整代碼）', st_chap))
add(Paragraph(f'每坪單價：最低 {min(sale_units)}／中位 {statistics.median(sale_units):.1f}／最高 {max(sale_units)} 萬/坪（中心件 115.5 萬/坪）', st_band))
for x in sale_disp:
    tag = '（中心件）' if x.get('is_center') else ''
    lu = f"・土地持分 {x['td']} 坪（約 {x['land_unit']} 萬/坪）" if x.get('td') and x.get('land_unit') else ('・持分未列' if not x.get('td') else '')
    tt = esc(title_of(x, TS))
    add(Paragraph(f"<b>{esc(x['id'])}</b>｜主題：{tt or '（池內未存主題）'}｜{esc(x['addr'])}{tag}", st_item))
    add(Paragraph(f"總價 {x['price']:,.0f} 萬・{x['qz']} 坪・每坪 {round(unit_yuan(x['unit'])):,} 元・{esc(x['floor'])}・{esc(x['age'])}・{esc(x['layout']) or '格局未標'}{lu}・距 {x['dgeo']} km" + (f"｜{esc(x.get('note'))}" if x.get('note') else ''), st_body))
    lid = x['id']
    add(Paragraph(f'<link href="https://sale.591.com.tw/home/house/detail/2/{lid}.html">591 掛牌頁（代碼 {lid}）</link>', st_url))

# ---------- 第二章 實價 ----------
add(Paragraph(f'第二章・3公里內 公寓型 三年內實價登錄（共 {len(LVR)} 件，112S4～115S3，依交易日倒序）', st_chap))
taishun = [r for r in LVR if '泰順街50巷' in r['addr']]
if taishun:
    add(Paragraph(f'中心同巷（泰順街50巷）實登 {len(taishun)} 件：', st_band))
    for r in taishun:
        d = str(r['date']); d = f'{d[:3]}/{d[3:5]}/{d[5:]}' if len(d) == 7 else d
        add(Paragraph(f'　{d}｜{esc(r["addr"])}｜{r["price_wan"]:,.0f} 萬・{r["bld_ping"]} 坪・每坪 {r["unit_wan_ping"]} 萬・{floor_disp(r, r.get("floor"))}/{esc(r.get("floors"))}・{esc(r.get("room"))}' + (f'・備註:{esc(r["note"])}' if r.get('note') else ''), st_line))
add(Paragraph('以下全量清單（依距離由近到遠；編號＝內政部實價登錄案號「季度-地段編號」）：', st_body))
for r in sorted(LVR, key=lambda r: (r.get('dgeo') is None, r.get('dgeo') or 0)):
    d = str(r['date']); d = f'{d[:3]}/{d[3:5]}/{d[5:]}' if len(d) == 7 else d
    nt = f'・備註:{esc(r["note"])}' if r.get('note') else ''
    add(Paragraph(f"[{r['season']}-{esc(r['gno'])}]｜{d}｜{esc(r['addr'])}｜{r['price_wan']:,.0f} 萬・{r['bld_ping']} 坪・每坪 {r['unit_wan_ping']} 萬・{floor_disp(r, r.get('floor'))}/{esc(r.get('floors'))}・{esc(r.get('room'))}・距 {r['dgeo']} km{nt}", st_line))

# ---------- 第三章 出租 ----------
add(Paragraph(f'第三章・3公里內 正在出租之相似標的（整層住家≥2房 {len(RENT)} 件＋套房 {len(SUITE)} 件，依距離由近到遠；編號＝591 完整代碼）', st_chap))
add(Paragraph('租屋地址精度＝591列表巷道級（約±150m）；坪數為 591 列表揭露坪數。', st_sub))
def rent_lines(items, prefix, style):
    for x in sorted(items, key=lambda x: (x.get('dgeo') is None, x.get('dgeo') or 0)):
        up = f'・每坪月租 {int(x["up"]):,} 元' if x.get('up') else ''
        el = '・有電梯' if x.get('elevator') in (True, 'True') else ''
        add(Paragraph(f"<b>{esc(x['id'])}</b>｜主題：{esc(title_of(x, TR)) or '（池內未存主題）'}｜{x['type']} {esc(x.get('layout')) or ''}", style))
        add(Paragraph(f"月租 {x['rent']:,} 元・{x['ping']} 坪{up}・{esc(x['floor'])}樓・距 {x['dgeo']} km{el}・{esc(x['addr'])}", style))
        add(Paragraph(f'<link href="https://rent.591.com.tw/rent-detail-{x["id"]}.html">591 租屋頁（代碼 {x["id"]}）</link>', st_url))
add(Paragraph('A 節・整層住家（2房以上，一般公寓出租行情）', st_band))
rent_lines(RENT, '6A-R', st_rent)
add(Paragraph('B 節・套房（獨立套房＋共生套房，供收租分割參考）', st_band))
rent_lines(SUITE, '6A-T', st_rent)

add(HRFlowable(width='100%', color=HexColor('#999999')))
add(Paragraph(f'方法與限制：① 3公里=以修正後門牌定位（TWD97/TM2→WGS84 已與 PROJ 對驗證，0 誤差）之直線距離。② 在售清單=11-13 全台北市 591 全量重掃快照（六＋高價帶、含 firstRow 越界防呆）＋逐件明細；缺明細之 69 件已逐件以掛牌頁同域驗證為 404（已下架，正確排除）；中心件因重掛漏抓，已以掛牌頁渲染資料補列並標註。③ 實價=內政部 lvr 季資料（僅留3年）公寓型・交易標的含房地。④ 套房租金含共生套房（kind 3）已標明。⑤ 編號制（Ed 11-13 定案）：買賣/出租標的＝591 完整掛牌代碼、實價成交＝內政部案號，不再使用報告流水號；主題＝591 掛牌頁標題（11-12 快照值，仲介後續可能修改）。', st_sub))

out = os.path.expanduser(f'~/HousePurchase/任務6A-泰順街50巷29號3樓-3公里相似公寓-篩選版-{today}.pdf')
os.makedirs(os.path.dirname(out), exist_ok=True)
doc = SimpleDocTemplate(out, pagesize=A4, topMargin=1.1*cm, bottomMargin=1.1*cm, leftMargin=1.1*cm, rightMargin=1.1*cm,
                       title='任務6A 泰順街50巷29號3樓 3km 相似公寓比較')
doc.build(story)
print('PDF_DONE', out, os.path.getsize(out), 'bytes')
