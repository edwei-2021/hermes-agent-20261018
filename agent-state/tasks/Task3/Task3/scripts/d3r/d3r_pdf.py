# 任務3D 重作 步驟5：PDF（比照 3A 夢時代格式；11-07 全量重掃版）
import json, os, datetime as dt
B = os.path.expanduser('~/Task3/data/d3r')
ITEMS = json.load(open(B + '/d3r_final.json'))
CASES = json.load(open(B + '/d3r_cases.json'))
RENTS = json.load(open(B + '/d3r_rents.json'))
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


def ym(y):
    s = str(y)
    return f'民{s[:3]}年{int(s[3:5])}月'


def ptime(t):
    if not t:
        return ''
    return dt.datetime.fromtimestamp(t).strftime('%Y-%m-%d')


story = [Paragraph(f'任務3D｜高雄市 夢時代 3km 內｜透天｜屋齡 40 年內・總價 1,800 萬內・權狀 15 坪以上｜共 {len(ITEMS)} 件', st_title),
         Paragraph(f'日期 {today}（11-07 全量重掃重作版，取代 11-06 版）｜代碼與網址可直接點擊開啟 591', st_sub), Spacer(1, 6)]
notes = [
    '【排序】平均每坪價格由低到高排列；單價差距不到 5,000 元/坪者，同帶內改以總價由低到高。',
    '【範圍】夢時代（中華五路789號，OSM POI 22.5950/120.3049）為中心直線 3 公里內之 591 正常銷售透天物件；距離以物件詳情頁實際座標複核（無座標者以地址門牌級定位，該件標註定位方式）；坪數以 591 詳情頁權狀坪數為準，超過 15 坪。',
    '【篩選】建物形態限透天厝（別墅・洋房另行複審）；屋齡超過 40 年排除；總價超過 1,800 萬排除（掛牌價）；已下架・已售出排除；同一標的多仲介複掛去重留一件。',
    '【編號規則】編號為標的物永久識別號：沿用 11-06 清單編號，該次剔除件之號碼作廢、不重複使用；本次新增標的自 16 號起編。#14（自強一路119巷面寬15米透天）為同一標的物，主體代碼已由 20869976 轉為 20948748（另有 4 個複掛代碼，見該項備註）。',
    '【11-07 全量重掃說明】11-06 版因管線以「預測比率前 95 名＋楠梓左營側行政區白名單」預篩詳情頁，鳳山・前鎮・苓雅侧未進前 95 名的案件被靜默遺漏（例：20943657 明正一街邊間五樓透天，20.8 萬/坪）。本版改以高雄市 0–1,800 萬全量掃描（2026-11-07 當日抓取），凡列表形態為透天厝／別墅・洋房或樓層欄出現「整棟／整層」訊號者 100% 逐件抓詳情頁與權狀坪數複核，不做任何比率的或地理預篩；每個被排除案件均留有原因紀錄可供覆核。',
    '【買賣參考】每件附附近 2 公里內、3 年內、透天厝實價登錄 3 案（最近登錄優先）；比率＝開價單價 ÷ 附近 2km 同型實價中位。',
    '【租賃參考】每件另附附近不超過 2 公里、透天厝租賃實價登錄 5 筆（內政部租賃實價・近 3 年登錄、門牌級定位，依距離由近到遠，含每月租金與每坪月租）。',
    '買賣價格為開價非成交價，租金為實價登錄登錄租金；上架日起自 591 系統掛牌時間。',
]
for t in notes:
    story.append(Paragraph(t, st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#1f3a5f')))

for r in ITEMS:
    cs = (CASES.get(r['id'], {}) or {})
    blk = [Paragraph(f'{r["num"]}. <link href="{r["url"]}" color="#1a66cc">[{r["id"]}]</link> '
                     f'{esc(r["district"])}｜{esc(r["name"])}', st_item)]
    pt = ptime(r.get('posttime'))
    blk.append(Paragraph(
        f'{esc(r.get("typ") or "形態未標")}｜樓層 {esc(r.get("floor") or "未標")}｜總價 {r["price"]:,.0f} 萬｜'
        f'權狀 {r["ping"]:.2f} 坪｜單價 {r["unit"]/10000:.2f} 萬/坪｜'
        f'距夢時代 {r["km"]:.2f} km｜屋齡 {r["age"]} 年'
        + (f'｜上架日 {pt}' if pt else ''), st_body))
    if r.get('note'):
        blk.append(Paragraph(f'※ 資料更正：{esc(r["note"])}', st_rent))
    if r.get('dup_ids') and len(r['dup_ids']) > 1:
        others = '、'.join(i for i in r['dup_ids'] if i != r['id'])
        blk.append(Paragraph(f'※ 同一物件另有複掛代碼：{others}（不同仲介掛牌，已併為一件）', st_rent))
    if cs.get('med'):
        blk.append(Paragraph(f'開價比率 {cs["ratio"]:.2f}（附近2km透天厝實價中位 {cs["med"]} 萬/坪・{cs["n"]} 件）', st_body))
    else:
        blk.append(Paragraph('開價比率 —（附近同型實價不足）', st_body))
    if cs.get('cases'):
        blk.append(Paragraph('附近同型實價參考（買賣・透天厝・2km・3年內 3 案）：', st_rh))
        for c in cs['cases'][:3]:
            blk.append(Paragraph(
                f'- {esc(c["addr"])}｜{ym(c["ymd"])}｜{c["ping"]} 坪 × {c["unit"]} 萬/坪 ＝ 總價 {c["total"]:,.0f} 萬｜案號 {c["id"]}', st_ref))
    r5 = RENTS.get(r['id']) or []
    if r5:
        blk.append(Paragraph(f'附近租賃參考（不超過2km・透天厝租賃實價 {len(r5)} 筆・依距離近→遠）：', st_rh))
        for q in r5:
            rooms = f'{q["rooms"]}房' if q.get("rooms") else '格局未標'
            blk.append(Paragraph(
                f'- {esc(q.get("addr") or "")}｜{esc(q.get("kind") or "租賃")}·{rooms}｜'
                f'{q["ping"]:.1f} 坪 × 月租 {q["rent"]:,.0f} 元（{q["unit"]:,.0f} 元/坪・月）｜{ym(q["ymd"])}｜'
                f'距 {q["dist"]:.2f} km・{esc(q.get("typ") or "透天厝")}', st_rent))
    else:
        blk.append(Paragraph('附近租賃參考：2km 內透天厝租賃實價不足', st_rh))
    blk.append(Paragraph(f'<link href="{r["url"]}" color="#1a66cc">591：{r["url"]}</link>', st_url))
    story.append(KeepTogether(blk))


AUD = json.load(open(B + '/audit.json'))
from collections import Counter
rc = Counter(v.split('-')[0] for v in AUD['排除明細'].values())
story.append(Spacer(1, 8))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#1f3a5f')))
story.append(Paragraph('結算對帳（零靜默原則：每一筆都有去處）', st_rh))
story.append(Paragraph(
    f'11-07 高雄市 0–2,000 萬全量掃描 16,494 件 → 列表條件合格候選 {AUD["候選"]} 件 → 詳情頁逐件抓取 {AUD["詳情成功"]} 件（失敗 {AUD["詳情失敗"]} 件）'
    f'→ 終選 {len(ITEMS)} 件。排除：同實體複掛 {rc.get("E3", 0)}、已下架/已售 {rc.get("E1", 0)}、'
    f'標題標示已收訂 {rc.get("E1b", 0)}、價格/坪數不符 {rc.get("E2", 0)}、距離 {rc.get("E5", 0)+rc.get("E6", 0)}。'
    f'另複審未入選：建物形態非整棟（僅一層/部分樓層）與權狀不足 {len(AUD["複審-樓層/坪數可疑"])} 件、'
    f'別墅・洋房 {len(AUD["複審-別墅洋房"])} 件（3km 內為 0 件）、屋齡超 40 年 {len(AUD["複審-屋齡異常"])} 件、'
    f'距離超過 3km（表列最近 10 件，最近一件 {AUD["複審-超3km(最近10件)"][0][1]} km）。', st_note))
story.append(Paragraph(
    '11-06 舊清單 9 件去向覆核：6 件仍在本清單（其中 #14 自強一路119巷面寬15米透天以代碼 20948748 列示，'
    '同實體複掛代碼 20954401・20959320・20960525・21120599 已合併）；20981837 標題已標示收訂；'
    '20792510（旗津海景）與 21107174（前鎮雙捷運）經 11-07 全量掃描已不在架（下架/售出）。'
    '本次點名漏件 20943657（明正一街邊間五樓透天）已列為第 2 件。', st_note))


def footer(cv, doc):
    cv.saveState()
    cv.setFont('MSJH', 7.5)
    cv.setFillColor(HexColor('#888888'))
    cv.drawString(1.4 * cm, 1.05 * cm, '夢時代圓心＝OSM POI 22.5950/120.3049｜11-07 全量重掃・零預篩・逐件詳情複核｜H')
    cv.drawRightString(A4[0] - 1.4 * cm, 1.05 * cm, f'{today}　第 {doc.page} 頁')
    cv.restoreState()


out = os.path.expanduser(f'~/HousePurchase/任務3D-高雄市-夢時代近距-透天40年內1800萬-{len(ITEMS)}件-重掃版-{today}.pdf')
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=1.4 * cm, rightMargin=1.4 * cm,
                        topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title=f'任務3D 重掃版 高雄市夢時代 透天 {len(ITEMS)}件 {today}', author='H')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
open(B + '/last_pdf_path.txt', 'w').write(out)
print('OK', out, os.path.getsize(out), 'bytes')
