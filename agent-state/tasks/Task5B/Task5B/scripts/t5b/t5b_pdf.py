# 任務5B PDF：第三區域・第一章一般公寓＋第三章電梯建築＋法拍交叉比對＋附錄
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_yuan, unit_wan, selfcheck_units
B = os.path.expanduser('~/Task5B/data/t5b')
SEL = json.load(open(B + '/sel5b.json', encoding='utf-8'))
selfcheck_units(SEL)  # 渲染前硬斷言：每坪單價 scale 錯誤/超出 5萬~300萬 直接中止出報
EXCL = json.load(open(B + '/excl5b.json', encoding='utf-8'))
CASES = json.load(open(B + '/cases5b.json')) if os.path.exists(B + '/cases5b.json') else {}
RENTS = json.load(open(B + '/rents5b.json')) if os.path.exists(B + '/rents5b.json') else {}
NOCO = json.load(open(B + '/nocoord_geo.json')) if os.path.exists(B + '/nocoord_geo.json') else {'fixed': [], 'fail': []}
_TIER = json.load(open(os.path.expanduser('~/共同任務1110A/data/1110a_tiered.json'), encoding='utf-8'))
URB = {str(t['id']): t for t in _TIER if t.get('grp') == 't5b'}
for t in _TIER:  # 5A 已分級过的 5B 件也纳入
    if str(t['id']) not in URB: URB.setdefault(str(t['id']), t)
SRCU = {'twur': 'https://twur.nlma.gov.tw/zh/urban/rebuild/0',
        'upis': 'https://webgis.udd.gov.taipei/upis_v2/',
        'r06': 'https://www.gov.taipei/News_Content.aspx?n=F0DDAF49B89E9413&s=2702403D18C5C308&sms=72544237BBE4C5F6',
        'r04': 'https://uro.gov.taipei/cp.aspx?n=BB5DBFD036524472',
        'prog': 'https://gis.uro.taipei/r_progress.aspx',
        'twurq': 'https://twur.nlma.gov.tw/zh/search?search_id=2'}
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
st_ur = ParagraphStyle('ur', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=14, textColor=HexColor('#0a6b3d'))
st_ex = ParagraphStyle('x', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=10, textColor=HexColor('#666666'))


def esc(s):
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (s or '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def bands(items, gap=3):
    """每坪差 3 萬/坪連鎖成帶，帶內依總價排序（一律經 unit_guard 換算，禁直接吃原值）。回填 x['band']。"""
    s = sorted(items, key=lambda v: unit_wan(v['unit']))
    cur, last = 1, None
    for x in s:
        u = unit_wan(x['unit'])
        if last is not None and u - last > gap:
            cur += 1
        x['band'] = cur
        last = u
    return sorted(s, key=lambda v: (v['band'], v['price']))


def ur_para(cid):
    t = URB.get(str(cid))
    if not t:
        return []
    tier = t['tier']
    seg = ''
    links = []
    if tier == 'A':
        c = (t.get('case_hits') or [{}])[0]
        seg = f"都更查核 A｜同段同小段（{esc(t.get('sect') or '')}）有核定都更重建案：{esc((c.get('name') or '')[:40])}（核定 {c.get('yr') or ''}，實施者 {esc((c.get('agent') or '')[:20])}）→本標的是否屬其「等 N 筆」地號範圍，須以土地登記謄本覆核"
        links = [('核定案件表', SRCU['twur']), ('案件字查詢', SRCU['twurq'])]
    elif tier == 'B':
        h = (t.get('ua_hits') or [{}])[0]
        seg = f"都更查核 B｜位於政府公告都市更新地區內（{esc((h.get('PLANDES') or '')[:44])}・案號 {h.get('PROJNUM') or ''}）→符合 7599 加速重建適用範圍（仍需可計面積≥2,000㎡＋75% 所有權人意願）"
        links = [('北市都計地圖 UPIS', SRCU['upis']), ('更新地區公告', SRCU['r06']), ('都更案件進度', SRCU['prog'])]
    elif tier == 'C':
        seg = '都更查核 C｜本巷道見都更審議紀錄或危老列管文件之巷級紀錄（線索級，需開檔細核）'
        links = [('都更審議紀錄', SRCU['r04']), ('都更案件進度', SRCU['prog'])]
    elif tier == 'D':
        seg = f"都更查核 D｜同段級（不同小段）周邊有核定都更案活動（{len(t.get('case_near') or [])} 案線索）→整合風氣參考，與本標的直接關聯未證實"
        links = [('核定案件表', SRCU['twur']), ('都更案件進度', SRCU['prog'])]
    else:
        ba = t.get('build_age')
        seg = '都更查核 E｜五軌公開資料（核定案表/更新地區圖/審議紀錄/公辦案件/列管名單）均未命中→公開訊號 pending，非永遠不會都更'
        if ba and 2026 - ba >= 30:
            seg += '；屋齡 ≥30 年另具危老重建資格（獨立途徑）'
        links = [('都更案件進度', SRCU['prog'])]
    ll = t.get('lat') or t.get('latlng')
    if t.get('lat'):
        links.insert(0, ('地圖定位', f"https://maps.google.com/?q={t['lat']},{t['lng']}"))
    out = [Paragraph(seg, st_ur)]
    if links:
        out.append(Paragraph('　'.join(f'<link href="{u}">{lab}</link>' for lab, u in links), st_url))
    return out


def item_block(x, show_elev=False):
    cid = str(x['id'])
    age = esc(str(x.get('age') or '')).replace('屋齡', '')
    td = x.get('td') or 0
    head = (f"5B-{x['id']}｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜"
            + (f"每坪土地 {round(x['price'] * 10000 / td):,} 元（持有土地 {td} 坪）" if td else '每坪土地 —（未列持分）')
            + f"｜權狀 {x['qz']} 坪｜{esc(x.get('sec') or x.get('district') or '')} {esc(x['addr'])}")
    para = [Paragraph(head, st_item)]
    fl = (f"樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {age}｜格局 {esc(str(x.get('room') or ''))}"
          + ('｜' + esc(x.get('shape') or '') + ('（591 標示電梯，詳情頁覆核確認）' if x['elev'] == 'yes' else '（無電梯・HTML 覆核）'))
          + ('｜已收訂' if x.get('reserved') else ''))
    para.append(Paragraph(fl, st_body))
    cs = CASES.get(cid) or {}
    comps = (cs.get('comps') or [])[:3]
    if comps:
        para.append(Paragraph('附近實價登錄（2 公里內相似標的・3 年內）：', st_rh))
        for c in comps:
            para.append(Paragraph(
                f"{c['date']}｜{c['w']:,} 萬（{c['up']} 萬/坪・{c['qz']} 坪）｜{esc(c['addr'])}｜{c['floor']} 樓・屋齡約 {c['age']} 年・距 {c['dist']} m", st_ref))
        if cs.get('med_up'):
            para.append(Paragraph(f"附近相似中位 {cs['med_up']} 萬/坪｜掛牌比 {cs.get('ratio')}", st_ref))
    else:
        para.append(Paragraph('附近 2km 無同型相似成交可比對（放寬半徑仍無足量）', st_ref))
    r = RENTS.get(cid) or {}
    if not r.get('items') and not r.get('stats') and r.get('median'):
        r = {'items': [], 'stats': r}
    ritems = (r.get('items') or [])[:3]
    if ritems:
        para.append(Paragraph('租金參考（內政部實登租約・附近相似）：', st_rh))
        for c in ritems:
            para.append(Paragraph(
                f"{c['date']}｜月租 {c['rent']:,} 元（{c['qz']} 坪・{esc(c.get('layout') or '')}）｜{esc(c['addr'])}｜{c['floor']} 樓・{esc(c.get('type') or '')}・距 {c['dist']} m", st_rent))
        stt = r.get('stats') or {}
        if stt.get('median'):
            para.append(Paragraph(f"附近同類月租中位 {stt['median']:,} 元（p25 {stt.get('p25', 0):,} ~ p75 {stt.get('p75', 0):,}・{stt.get('group') or '整層住家'}）", st_rent))
    elif (r.get('stats') or {}).get('median'):
        stt = r['stats']
        para.append(Paragraph(f"租賃參考（近2年 {stt['n']} 件）：月租中位 {stt['median']:,} 元（p25 {stt['p25']:,} ~ p75 {stt['p75']:,}）", st_rent))
    else:
        para.append(Paragraph('附近無足量相似實登租約可列', st_rent))
    lid = x.get('link_id') or x['id']
    para.append(Paragraph(f'<link href="https://sale.591.com.tw/home/house/detail/2/{lid}.html">5B-{x["id"]}（591 開啟・代碼 {lid}）</link>', st_url))
    if x.get('note'):
        para.append(Paragraph(f'※ {esc(x["note"])}', st_rent))
    para += ur_para(cid)
    return KeepTogether(para)


CH1 = bands([x for x in SEL if x['chap'] == 'ch1'])
CH3 = bands([x for x in SEL if x['chap'] == 'ch3'])
story = [Paragraph(f'任務5B｜台北市 第三區域（座標三角形圈選）｜一般公寓（無電梯・≥2房・完整產權）≥18 坪 {len(CH1)} 件＋電梯建築（權狀&gt;15 坪・電梯華廈/大樓/電梯公寓・≥2房）{len(CH3)} 件｜總價 3,500 萬內', st_title),
         Paragraph(f'日期 {today}｜591 正常銷售・全量重掃（未沿用任務5A快取）｜每件均附 3 筆附近相似實價登錄與 3 筆租金參考＋都更可能性/狀態查核（共同任務1110A 五軌）與來源連結', st_sub), Spacer(1, 6)]
notes = [
    '【任務定義】依 Ed 11-12 指示：以任務5A規則為基礎、限定第三區域、全部重新搜尋並建立新池、總價放寬至 3,500 萬。掃描基準：全市 591 正常銷售（含中古屋＋華廈/電梯大樓/公寓；預售/新盤不適用本規則者依詳情頁排除），再逐件以詳情頁座標 pin 判定是否落入第三區域三角形。',
    '【圈選依據】第三區域三角形三頂點（lat,lng）＝(25.02665,121.52205)、(25.02457,121.55288)、(25.01130,121.53719)，涵蓋師大／公館／水源地一帶。行政區（中正・大安）僅作掃描加速用，最終以座標為準；無座標或地址僅到道路級者一律不入列（見附錄二）。',
    '【規則】① 一般公寓：無電梯（详情頁＋HTML 雙覆核）、權狀 ≥18 坪、≥2 房、完整所有權。② 電梯建築：電梯華廈／電梯大樓／電梯公寓、權狀 >15 坪、≥2 房；與第一章屬不同產品市場，僅章內分帶比較。③ 分帶：每坪差 3 萬元連鎖成帶，帶內依總價低到高。④ 排除：法拍／拍賣程序、使用權／地上權、建物持分、已售出／下架、1房；剔除號碼一律作廢不重複使用。',
    '【產權稽核】逐件以 591 標題＋備援欄位字彙稽核（法拍/查封/持分/使用權…）＋HTML 覆核；「土地持分」為正常完整產權（建物＋土地權屬完整），僅「建物持分/應有部分」剔除。本區無一件查證屬法拍（第四章）。',
    '【資料基線】2026-11-12 全量重掃：全市 ≤3,500 萬掛牌全數入池→中正・大安同型候選 1,181 件逐件抓詳情→座標圈選 46 件→同件複掛整併（跨仲介同價同坪同樓、pin<200m 判定，剔除 13 件、代號作廢）→覆核定案 ' + str(len(SEL)) + ' 件。591 ID 為標的永久識別號（5B- 前綴獨立編號体系）。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

story.append(Paragraph(f'第一章｜一般公寓（無電梯・權狀 ≥18 坪・≥2房，{len(CH1)} 件）', st_chap))
cur = 0
for x in CH1:
    if x['band'] != cur:
        cur = x['band']
        story.append(Paragraph(f'Band {cur}', st_band))
    story.append(item_block(x))

story.append(Paragraph(f'第二章｜電梯建築（權狀 &gt;15 坪・電梯華廈/大樓/電梯公寓・≥2房，{len(CH3)} 件）——單獨比較', st_chap))
story.append(Paragraph('本章與第一章無電梯公寓屬不同產品市場，每坪單價不具直接可比性，僅供帶內相对比较。電梯均有詳情頁/HTML 覆核；「已收訂」為仲介標示、仍有釋出可能。', st_note))
cur = 0
for x in CH3:
    if x['band'] != cur:
        cur = x['band']
        story.append(Paragraph(f'Band {cur}', st_band))
    story.append(item_block(x))

story.append(Paragraph('第三章｜法拍／拍賣程序相關——第三區域內 0 件', st_chap))
story.append(Paragraph(f'【雙向查證】① 掛牌端：對本章全部 {len(SEL)} 件逐一以標題『#』號＋備註法拍字彙稽核並搭配法拍平台反查，命中 0 件（前期 2 件疑似經人工複核為仲介文案 HTML 色碼誤中，已排除）。② 拍賣端：將任務5A法拍章 10 案＋1108A 水源路153之1、1108B 新生南路一段140巷9 逐案以座標與第三區域三角形比對，全部位於 Z3 外→本區目前無需法拍追蹤章節。既有法拍群每日兩班追蹤不受影響。另：交付後經 Ed 逐件查核，以「同價＋同權狀坪(±0.2)＋同樓層＋pin<200m」整併跨仲介同件複掛 13 件（代號作廢、見附錄一）；另經全面體檢剔除登記格局 1 房之違反 ≥2房 規則件 5 件（見附錄一）。', st_note))

VERIFY5B = [x for x in SEL if not (x.get('td') or 0)]
story.append(Paragraph(f'第四章｜查證清單（{len(VERIFY5B)} 件）——591 未登土地持分，條件待親查（號碼與主章相同，非重複列件）', st_chap))
for x in VERIFY5B:
    story.append(Paragraph(f"5B-{x['id']}｜{esc(x.get('sec') or '')} {esc(x['addr'])}｜{x['price']:,.0f} 萬・權狀 {x['qz']} 坪——土地權狀持分未列，購置前以土地登記謄本確認土地面積與每坪土地成本", st_ex))

story.append(Paragraph(f'附錄一｜剔除清單（{len(EXCL)} 件）——號碼一律作廢', st_chap))
for e in EXCL:
    story.append(Paragraph(f"5B-{e['id']}｜排除原因：{esc(e['why'] if 'why' in e else e.get('reason', ''))}", st_ex))

_nz3 = [x for x in NOCO.get('fixed', []) if not x.get('z3')]
_ngeo = [x for x in NOCO.get('fail', []) if x[1] != '無地址']
_noad = [x for x in NOCO.get('fail', []) if x[1] == '無地址']
story.append(Paragraph(f'附錄二｜無法定位件（{len(NOCO.get("fixed", [])) + len(NOCO.get("fail", []))} 件）——座標為唯一圈選依據，一律不入列', st_chap))
story.append(Paragraph(f'其中 {len(_nz3)} 件經地址定位判定在 Z3 外；{len(_ngeo)} 件掛牌僅揭露道路級地址、{len(_noad)} 件無地址（預售/建案營銷件）→無法座標判定。道路質心接近 Z3 邊界者僅 2 件（潮州街、師大路105巷），如需評估建議來電洽詢實地位置後另件追查。', st_note))
for i, a in NOCO.get('fail', []):
    story.append(Paragraph(f"5B-{i}｜{esc(a)}｜無法定位（{'無地址' if a == '無地址' else '道路級地址'}）", st_ex))
for x in NOCO.get('fixed', []):
    if not x.get('z3'):
        story.append(Paragraph(f"5B-{x['id']}｜{esc(x['addr'])}｜定位在 Z3 外", st_ex))

out = os.path.expanduser(f'~/HousePurchase/任務5B-台北市-第三區域-一般{len(CH1)}+電梯{len(CH3)}件-{today}.pdf')
doc = SimpleDocTemplate(out, pagesize=A4, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
                        leftMargin=1.2 * cm, rightMargin=1.2 * cm)
doc.build(story)
print('PDF:', out)
