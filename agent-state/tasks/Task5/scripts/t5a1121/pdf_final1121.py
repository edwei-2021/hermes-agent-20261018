# 任務5A 步驟6（v3）：小公寓／一般公寓／法拍進行中／查證／附錄；每件 3 筆實價＋3 筆租賃案例
import json, os, re, sys, datetime as dt
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_yuan, unit_wan, selfcheck_units
B = os.path.expanduser('~/Task5/data/t5a1121')
MAIN = json.load(open(B + '/main.json'))
SE4 = json.load(open(B + '/sel5.json', encoding='utf-8'))
selfcheck_units(MAIN); selfcheck_units(SE4)  # 渲染前硬斷言每坪 scale（unit_guard）
import json as _j4
EXCL4 = json.load(open(B + '/excl5.json', encoding='utf-8'))
NORMAL_P = [x for x in MAIN if not x.get('small') and not x.get('special')]
SPECIAL = [x for x in MAIN if x.get('special')]
VERIFY = json.load(open(B + '/verify.json'))
AUC = json.load(open(B + '/auc_ch.json'))
EXCL = json.load(open(B + '/excluded.json'))
FINAL = {str(x['id']): x for x in json.load(open(B + '/final.json'))}
for _f in ('final5.json', 'sel5.json'):
    try:
        for x in json.load(open(B + '/' + _f)):
            FINAL.setdefault(str(x['id']), x)
    except Exception:
        pass
CASES = json.load(open(B + '/cases.json')) if os.path.exists(B + '/cases.json') else {}
RENTS = json.load(open(B + '/rents_live.json')) if os.path.exists(B + '/rents_live.json') else {}
# 共同任務1110A 都更查核結果（五軌：核定案表/更新地區矢量圖/審議紀錄/公辦案件/列管名單）
_TIER = json.load(open(os.path.expanduser('~/Task5/data/t5a1121/1110a_tiered.json'), encoding='utf-8'))  # 共同任務1110A tiered ∪ 本輪194件重算（同一產出、合併版）
URB = {str(t['id']): t for t in _TIER}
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
    s = re.sub(r'5A-(?=\d)', '', str(s))  # 殘留舊流水號前綴一律去前綴（5A-20681103→20681103）
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (s or '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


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
    if t.get('lat'):
        links.insert(0, ('地圖定位', f"https://maps.google.com/?q={t['lat']},{t['lng']}"))
    out = [Paragraph(seg, st_ur)]
    if links:
        out.append(Paragraph('　'.join(f'<link href="{u}">{lab}</link>' for lab, u in links), st_url))
    return out


NEW_1113 = set(map(str, json.load(open(B + '/added_ids_1113.json')))) if os.path.exists(B + '/added_ids_1113.json') else set()
DIFF1113 = json.load(open(B + '/pool_diff_1113.json')) if os.path.exists(B + '/pool_diff_1113.json') else {}
def low_floor(fl):
    import re as _re
    s = str(fl or '')
    m = _re.match(r'\s*(\d+)\s*F', s) or _re.match(r'\s*(\d+)\s*/', s) or _re.match(r'\s*(\d+)\s*樓', s)
    if not m:
        m2 = _re.search(r'(?:^|[^0-9])([123])\s*樓', s)
        return int(m2.group(1)) if m2 else None
    v = int(m.group(1))
    return v if 1 <= v <= 15 else None
def marks_of(x):
    f = low_floor(x.get('floor'))
    mk = f'【{f}樓・低樓層】' if f in (1, 2, 3) else ''
    nw = '【新增】' if str(x['id']) in NEW_1113 else ''
    return mk + nw


def item_block(x, with_cases=True, show_head=True):
    cid = str(x['id'])
    zone = '＋'.join(z.replace('第', '').replace('區域', '') for z in x['zones'])
    age = esc(str(x.get('age') or '')).replace('屋齡', '')
    para = []
    if show_head:
        head = (f"{x['id']}{marks_of(x)}｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜"
                + (f"每坪土地 {x['td_unit']:,} 元（持有土地 {x['td']} 坪）" if x.get('td') else '每坪土地 —（未列持分）')
                + f"｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}")
        para.append(Paragraph(head, st_item))
        para.append(Paragraph(f"樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {age}｜區域：第{zone}區域"
                              + ('｜小公寓（權狀&lt;18坪）' if x.get('small') else ''), st_body))
    if with_cases:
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
        ritems = (r.get('items') or [])[:3]
        if ritems:
            para.append(Paragraph('租金參考（591租屋網・目前刊登中【分租套房】・物件 pin 直線距離）：', st_rh))
            for c in ritems:
                ag = f"・刊登 {c['age_days']} 天" if c.get('age_days') is not None else ''
                para.append(Paragraph(
                    f"{esc(c['type'])}｜月租 {c['rent']:,} 元（{c.get('qz') or '?'} 坪・{esc(c.get('layout') or '')}）｜{esc(c['addr'])}｜距 {c['dist']} m{ag}｜<link href=\"{c['url']}\">591</link>", st_rent))
            stt = r.get('stats') or {}
            if stt.get('median'):
                para.append(Paragraph(f"800m 內分租套房刊登月租中位 {stt['median']:,} 元（p25 {stt.get('p25', 0):,} ~ p75 {stt.get('p75', 0):,}・{stt.get('group') or ''}・{stt.get('n', 0)} 件）", st_rent))
        elif (r.get('stats') or {}).get('median'):
            stt = r['stats']
            para.append(Paragraph(f"租賃參考：800m 內分租套房刊登月租中位 {stt['median']:,} 元（p25 {stt['p25']:,} ~ p75 {stt['p75']:,}・{stt['n']} 件）", st_rent))
        else:
            para.append(Paragraph('3km 內目前無刊登中相似租盤', st_rent))
    para.append(Paragraph(f'<link href="{x["url"]}">{x["id"]}（591 開啟）</link>', st_url))
    para += ur_para(cid)
    return KeepTogether(para)


story = [Paragraph(f'任務5A｜台北市 三個指定座標區域｜公寓（無電梯・≥2房・完整產權）≥20 坪・1–3 樓 {len(NORMAL_P)} 件＋電梯建築（權狀&gt;15 坪・電梯華廈/大樓/電梯公寓・≥2房）{len(SE4)} 件＋特別放行 {len(SPECIAL)} 件｜總價 3,000 萬內・單價 ≤115 萬/坪', st_title),
         Paragraph(f'日期 {today}｜591 正常銷售｜代碼與網址可直接點擊開啟 591｜每件均附 3 筆附近相似實價登錄與 3 筆租金參考＋都更可能性/狀態查核（共同任務1110A 五軌）與來源連結', st_sub), Spacer(1, 6)]
notes = [
    '【本版規則】① 11-11 規則改版：權狀 <18 坪之公寓一律排除（原小公寓章 13 件移入附錄作廢）；電梯建築（電梯華廈／電梯大樓／電梯公寓）以權狀 >15 坪、2 房以上、總價 3,000 萬內為限（Ed 11-12 更正），獨立為第三章，單獨分帶比較（分帶規則同：每坪差 3 萬元連鎖、帶內總價排序），與主清單互不混排。② 每件標的均附附近 2 公里內相似標的之實價登錄 3 筆（3 年內，不足時依序放寬半徑至 3、4 公里）與 591租屋網「目前刊登中」【分租套房】3 筆（Ed 11-16 改版：租金參考改用分租套房、不用整間；物件 pin↔租盤 pin 直線距離 3km 內最近 3 筆，不足時以獨立套房／雅房補列並標註類別；另附 800m 內分租套房刊登月租中位作參考租金帶）。③ 複掛去重：同價＋同權狀坪＋同樓層＋同屋齡視為同一標的，僅保留最早掛牌一件（其餘號碼作廢）。④ 公寓定義：格局至少 2 房（591 標題或登記為套房/1房者排除）。',
    '【主要指標】總價、每坪（總價÷權狀坪數）、每坪土地（總價÷持有土地坪數）。土地持分以 591 詳情頁登記值為準；未列持分者見第五章查證清單。',
    '【排序】各章內依平均每坪價格低到高；相鄰每坪差 3 萬元內連鎖成帶，帶內依總價低到高。',
    '【範圍】三個座標區域為唯一圈選依據；以詳情頁 pin 判定，pin 與登記地址定位差 >2km 者經反查覆核（假 pin 已排除）。',
    f'【資料基線】本版為 2026-11-21 交付版：快照＝11-20 全量重掃（六價格帶 0–3,600 萬、零預篩）∪ 11-13 聯集池重建；與 11-13 基線池（10,967 戶）雙向 diff＝新增 {DIFF1113.get("added_n","?")} 件（全部標【新增】）、快照缺席 {DIFF1113.get("gone_n","?")} 件；其中命中前版清單者經 m.591＋桌面頁雙通道覆核（11-21）：確認下架 {DIFF1113.get("gone_dead","?")} 件（剔出並列附錄四、號碼作廢）、仍掛牌 {DIFF1113.get("gone_alive","?")} 件（聯集池保留續列，佐證單次掃描缺席≠下架之紀律）。實價與租金均為本版重抓（實價 2 公里內相似・3 年內；租金為 591 目前刊登中分租套房）。591 ID 為標的永久識別號，剔除之號碼一律作廢、不重複使用。',
    '【11-13 標示改版（Ed 指示）】① 編號一律使用 591 完整掛牌代碼（不再用 5A-流水號）。② 現況樓層為 1、2、3 樓之標的，於編號後標【N樓・低樓層】。③ 本次全量重掃新發現之標的標【新增】。',
    '【特別警示】大同區興城街另有已知地上權案件（非本清單標的）；該街一帶購置前務必調閱土地登記謄本確認產權型別。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

SMALL = [x for x in MAIN if x.get('small')]
NORMAL = [x for x in MAIN if not x.get('small') and not x.get('special')]
SMALL_X = [x for x in MAIN if x.get('small')]

story.append(Paragraph(f'第一章｜一般公寓（權狀 ≥20 坪・1–3 樓，{len(NORMAL)} 件）', st_chap))
cur = 0
for x in NORMAL:
    if x['band'] != cur:
        cur = x['band']
        story.append(Paragraph(f'Band {cur}', st_band))
    story.append(item_block(x))

story.append(Paragraph(f'第二章｜特別放行例外物件（{len(SPECIAL)} 件）——Ed 11-11 指示列入', st_chap))
story.append(Paragraph('本章物件不受常規規則（≥18 坪／≥2房／土地持分）限制，由 Ed 於 2026-11-11 逐件指示特別放行；例外原因各見備註，編號照常、不作廢。', st_note))
for x in sorted(SPECIAL, key=lambda v: v['price']):
    story.append(item_block(x, show_head=True))
story.append(Paragraph(f'第三章｜電梯建築（權狀 &gt;15 坪・電梯華廈/大樓/電梯公寓・≥2房・{len(SE4)} 件）——單獨比較', st_chap))
story.append(Paragraph('本章依 Ed 11-12 更正規則：電梯華廈／電梯大樓／電梯公寓，權狀 >15 坪、2 房以上、總價上限 3,000 萬（與主章同），單獨分帶與排序（每坪差 3 萬元連鎖成帶，帶內依總價）。與第一章無電梯公寓屬不同產品市場，每坪單價不具直接可比性，僅供分帶內相对比较。', st_note))
cur = 0
for x in SE4:
    if x['band'] != cur:
        cur = x['band']
        story.append(Paragraph(f'Band {cur}', st_band))
    fl = ('電梯・' + esc(x.get('shape') or '')) + ('｜已收訂' if x.get('reserved') else '') + ('｜591 文案含「都更」字样' if x.get('ur_kw') else '')
    story.append(Paragraph(fl, st_body))
    story.append(item_block(x))

# —— 法拍章：任務二（台北市每日法拍掃描）交互比對 ——
import json as _j
_a34 = _j.load(open(B + '/auc34_zone.json'))
_inzone = [r for r in _a34 if r.get('zones')]
_cheap = sorted([r for r in _inzone if r['fp'] <= 3000], key=lambda r: r['fp'])
_exp = '；'.join(f"{r['addr']}（底價 {r['fp']:,} 萬，土地持分 {r['land_share']*100:.1f}%，{'不點交' if '不點交' in (r.get('deliver') or '') else '點交'}）" for r in _cheap)
story.append(Paragraph(f'第四章｜法拍／拍賣程序相關（{len(AUC)} 筆掛牌・9 案）——查證屬法拍或曾進入拍賣程序', st_chap))
story.append(Paragraph('【本章依據 Ed 11-12 指示重組】依 591 標題『#』號、掛牌坪數與法拍登記坪數相符性、法拍平台（法院／104法拍網／行政執行署金拍）逐案交叉查證，確認下列掛牌其實為法拍或拍賣相關標的，自第三章移入本章；每件附案號、拍次、開標日、底價與風險。掛牌價低於現行拍賣底價者＝仲介以推估三拍價（一拍×0.64）吸引詢問，非現行取得成本。本章全部標的已由長期任務「5A法拍群」每日兩班（12:30／19:30）追蹤拍次與狀態變化，僅狀態改變時通知。', st_note))
_a34 = _j.load(open(B + '/auc34_zone.json'))
_inzone = [r for r in _a34 if r.get('zones')]
story.append(Paragraph(f'【與任務二交互比對】以臺北市法拍每日掃描逐件套三區域多邊形：2026-11-09 在售 34 件中三區域內 {len(_inzone)} 件，其土地持分未達 100% 或總價超過 3,000 萬，依常規規則不入主清單章；本章標的則由 591 掛牌端反查拍賣程序而得（兩個方向互補）。', st_note))
for cid, a in AUC.items():
    x = FINAL.get(cid)
    head = f"{cid}" + (marks_of(x) if x else ('【新增】' if str(cid) in NEW_1113 else ''))
    if x:
        head += f"｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}"
    para = [Paragraph(head, st_item),
            Paragraph(f"法拍案號：{esc(a['case'])}｜{esc(a['round'])}｜開標日 {esc(a['bid_date'])}｜底價：{esc(a['floor_price'])}", st_body),
            Paragraph(f"目前狀態：{esc(a.get('status', ''))}", st_body),
            Paragraph(f"拍賣標的：{esc(a['target'])}｜產權：{esc(a['own'])}｜點交：{esc(a['deliver'])}", st_body),
            Paragraph(f"說明：{esc(a['note'])}", st_body)]
    lk = [f'<link href="https://www.591.com.tw/room/detail.html?id={cid}">591 掛牌</link>',
          '<link href="https://twforeword.twforeword.com/">法院拍公告查詢</link>']
    for u in a.get('links', []):
        lk.append(f'<link href="{u}">拍賣頁</link>')
    para.append(Paragraph('　'.join(lk), st_url))
    story.append(KeepTogether(para))

story.append(Paragraph(f'第五章｜查證清單（{len(VERIFY)} 件）——未登土地持分或格局，條件待親查', st_chap))
for x in VERIFY:
    story.append(item_block(x))

story.append(Paragraph(f'附錄｜排除清單（{len(EXCL)} 件）——號碼一律作廢', st_chap))
for e in EXCL:
    story.append(Paragraph(f"{e['id']}｜{esc(e['addr'])}｜排除原因：{esc(e['why'])}", st_ex))

story.append(Paragraph(f'附錄二｜11-11 規則剔除：權狀 <18 坪公寓（{len(SMALL_X)} 件）——號碼一律作廢', st_chap))
for e in SMALL_X:
    story.append(Paragraph(f"{e['id']}｜{esc(e['addr'])}｜排除原因：Ed 11-11 規則：<18 坪公寓不考慮（電梯建築見第三章）", st_ex))
story.append(Paragraph(f'附錄三｜電梯章節覆核剔除（{len(EXCL4)} 件）', st_chap))
for e in EXCL4:
    story.append(Paragraph(f"{e['id']}｜{esc(e['addr'])}｜排除原因：{esc(e['why'])}", st_ex))
_gone_r = json.load(open(B + '/gone_in_report_1113.json')) if os.path.exists(B + '/gone_in_report_1113.json') else []
story.append(Paragraph(f'附錄四｜11-21 覆核時已下架（命中前版清單，{len(_gone_r)} 件）——號碼一律作廢', st_chap))
for e in _gone_r:
    story.append(Paragraph(f"{e['id']}｜{esc(e.get('addr') or '')}｜前版所屬：{esc(e.get('grp') or '')}・11-20 快照＋11-21 雙通道覆核確認已下架", st_ex))

# —— 附錄五｜信義房屋同規則掛牌對照（Ed 11-19 雙源standing rule；新增章節、非基準版內文） ——
SY = json.load(open(B + '/sinyi_items.json', encoding='utf-8'))
story.append(Paragraph(f'附錄五｜信義房屋同規則掛牌對照（{len(SY)} 件）——編號為信義官網代碼；Ⓢ＝協賣/受託', st_chap))
story.append(Paragraph('同一套篩選（公寓 1–3 樓・≥20 坪・≤115 萬/坪；電梯 >15 坪・公設比 ≤20%・≤115 萬/坪・總價 3,000 萬內）套用於信義房屋台北市正常銷售池（11-21 掃描）。土地持分欄位信義官網多數未登載，以「未列持分」顯示；實價/租金對照資料源與正文相同。', st_note))
for x in sorted(SY, key=lambda v: (v.get('zone') or '', v['price'])):
    zz = (x.get('zone') or '').replace('第', '').replace('區域', '')
    _fl = esc(x.get('floor') or '')
    _age = x.get('age')
    _age = f'{_age:.0f}年' if isinstance(_age, (int, float)) else esc(str(_age or ''))
    head = (f"{x['id']}{'【Ⓢ協賣】' if x.get('coop') else ''}｜{x['price']:,.0f} 萬｜每坪 {round(x['unit']):,} 元｜每坪土地 —（未列持分）｜"
            f"權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x.get('title') or x.get('addr') or '')}")
    story.append(KeepTogether([
        Paragraph(head, st_item),
        Paragraph(f"樓層 {_fl}｜屋齡 {_age}｜區域：{esc(zz)}｜來源：信義房屋", st_body)]))
    story.append(Paragraph(f'<link href="{x["url"]}">{x["id"]}（信義開啟）</link>', st_url))

out = os.path.expanduser(f'~/HousePurchase/任務5A_台北市_三區域公寓_一般{len(NORMAL)}_電梯15坪以上{len(SE4)}件_信義Ⓢ{len(SY)}_{today}.pdf')
doc = SimpleDocTemplate(out, pagesize=A4, topMargin=1.3 * cm, bottomMargin=1.3 * cm,
                        leftMargin=1.2 * cm, rightMargin=1.2 * cm)
doc.build(story)
print('PDF:', out)
