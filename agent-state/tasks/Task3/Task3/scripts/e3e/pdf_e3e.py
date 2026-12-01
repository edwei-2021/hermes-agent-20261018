# 任務3E PDF：自強一路119巷 #14 中心 5km 土地/透天＋地價估算＋#14 土地價值
import json, os, math, datetime as dt
B = os.path.expanduser('~/Task3/data/e3e')
today = dt.date.today().isoformat()
land = json.load(open(B + '/sel_land.json'))
house = json.load(open(B + '/sel_house.json'))
seg = json.load(open(B + '/seg_med.json'))
split = json.load(open(B + '/split_rows.json'))
au = json.load(open(B + '/auction_ks.json'))

CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))

def wan(v):
    return f'{v/10000:,.0f}萬'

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
st_note = ParagraphStyle('n', fontName='MSJH', fontSize=8.5, leading=13.5)
st_h2 = ParagraphStyle('h', fontName='MSJH-B', fontSize=11.5, leading=16, spaceBefore=12, spaceAfter=4,
                       textColor=HexColor('#123f6d'))
st_item = ParagraphStyle('i', fontName='MSJH-B', fontSize=9.5, leading=13.5, spaceBefore=6)
st_body = ParagraphStyle('b', fontName='MSJH', fontSize=9, leading=13, leftIndent=14)
st_ref = ParagraphStyle('r', fontName='MSJH', fontSize=8, leading=11.5, leftIndent=24, textColor=HexColor('#3a5570'))
st_url = ParagraphStyle('u', fontName='MSJH', fontSize=8, leading=11, leftIndent=14, textColor=HexColor('#1a66cc'))
st_key = ParagraphStyle('k', fontName='MSJH-B', fontSize=9.5, leading=14, leftIndent=14, textColor=HexColor('#7a3800'))


def esc(s):
    def keep(ch):
        if not (' ' <= ch < '\uffff'):
            return False
        o = ord(ch)
        return not (0x2190 <= o <= 0x2bff)
    s = ''.join(ch for ch in (s or '') if keep(ch))
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

story = [Paragraph('任務3E｜鳳山自強一路119巷（3D #14）為中心 5 公里｜土地・透天・地價・#14 土地價值', st_title),
         Paragraph(f'日期 {today}｜中心：鳳山區自強一路119巷（座標 22.5888, 120.3262，R5 五福站／五福國小圈）｜代碼與網址可直接點擊', st_sub), Spacer(1, 6)]
notes = [
 '【收集範圍】以 3D #14［20869976］為中心直線 5 公里；依指定僅收鳳山區／前鎮區近側標的（5km 圓觸及的大寮、小港、苓雅、三民、大樹等區不納入）。',
 '【標的類型】591 正常銷售之土地（全部使用分區）與透天類建物（逐件以樓層欄複查，總樓層超過 5 樓且僅佔一層者非透天、已排除）；法拍以司法執行池 11-07 更新版比對。',
 '【法拍口徑】以最新拍次底價列示，並標明拍次；債務總額需逐案解析法院公告，本次因 5km 內無合格法拍標的（見第五節）而未展開。',
 '【道路性質】逐件以座標＋門牌地址分級：主要道路（鳳山／前鎮 32 條主幹道，以門牌庫道路定位取沿線點計算距離）／次要道路／主要道路之大型巷（巷號≥100）／主要道路側巷／一般巷道／巷弄內側（附最近主要道路距離）。',
 '【地價口徑】内政部實價登錄近 3 年土地交易（段級定位，段質心取 591 土地掛牌詳情頁實際座標）＋透天實價房地分離反推（造價 20 萬/坪、RC 使用年限 50 年直線折舊、扣車位）。行政區中位不作單價基準。',
 '【開價非成交】591 列表為仲介開價；實價登錄為申報登錄價，可能含特殊交易。',
]
for n in notes:
    story.append(Paragraph(esc('・' + n), st_note))

# —— 一、當地地價估算 ——
story.append(Paragraph('一、當地土地市價估算（中心 5km、鳳山／前鎮）', st_h2))
seg_rows = sorted([(v['km'], k, v) for k, v in seg.items() if v['km'] is not None and v['km'] <= 5.0 and v['n'] >= 3],
                  key=lambda t: t[0])
story.append(Paragraph('(1) 段級土地實價中位（近 3 年實價土地交易，元/坪）', st_item))
for km, k, v in seg_rows:
    story.append(Paragraph(esc(f'{k}段｜距中心 {km}km｜n={v["n"]}｜每坪中位 {v["med"]:,} 元（p25 {v["p25"]:,} ～ p75 {v["p75"]:,}）'), st_ref))
story.append(Paragraph('(2) 透天實價「房地分離」反推之地價（5km RC 透天、扣車位與建物殘值）', st_item))
u = sorted(r['land_unit'] for r in split)
n15 = sorted(r['land_unit'] for r in split if r['km'] <= 1.5)
story.append(Paragraph(esc(f'全 5km n={len(split)}：p25 {u[len(u)//4]:,}｜中位 {u[len(u)//2]:,}｜p75 {u[len(u)*3//4]:,} 元/坪'), st_ref))
story.append(Paragraph(esc(f'中心 1.5km 內 n={len(n15)}：中位 {n15[len(n15)//2]:,} 元/坪'), st_ref))
story.append(Paragraph('結論', st_item))
for t in [
 '住宅區建築用地（可蓋透天之街廓內土地）：約 32 ～ 56 萬/坪，中位約 42 萬/坪（房地分離法 1.5km 內中位 41.7 萬/坪）。',
 '原始土地全用途（含農地、畸零地、持分、道路保留地）：段級實價中位 6 ～ 41 萬/坪；住宅段（仁愛 24.3 萬、新生 23.1 萬、鎮昌 25.3 萬）為空地交易基準。',
 ' commercially 熱區（獅甲、南華、四甲）40 ～ 87 萬/坪；外圍農牧（過埤、新庄子部分）6 ～ 24 萬/坪。',
]:
    story.append(Paragraph(esc('・' + t), st_body))

# —— 二、#14 土地價值 ——
story.append(Paragraph('二、#14 鳳山區自強一路119巷（面寬15米7房透天）——土地價值估算（11-07 依新掛牌實登坪數修正版）', st_h2))
for t in [
 '標的基本（11-07 新掛牌實查）：591 新代碼 20960525「五甲核心｜R5捷運｜五福國小｜面寬15米7房透天」（原掛牌 20869976 已下架改掛，同一標的）｜開價 1,680 萬｜權狀 40.08 坪（主建物 35.671＋附屬 4.404）｜土地坪數 30.552 坪（掛牌頁實登，已確認）｜屋齡 20 年｜整棟 2 樓（1F～2F/2F）｜7 房 2 廳 3 衛｜坐東南朝西北｜無車位｜4 米活巷、頂樓鐵皮增建。',
 '結構與使用（委託人補充）：鐵皮屋、鋼骨結構；建物權狀登記 40 坪，實際使用含違建超過 75 坪（鐵皮加蓋約 35 坪）。',
 '(1) 土地價值＝實登土地 30.552 坪 × 當地建築用地單價：附近 1.5km 透天實價房地分離反推中位 41.7 萬/坪（p25 31.8～p75 55.6）；本標的位於自強一路119巷（4 米活巷、非臨主幹道面）但 15 米面寬於同圈巷內屬稀少，取 33 ～ 45 萬/坪。',
 '  → 土地價值＝30.552 × 33～45 萬 ＝ 1,010 ～ 1,370 萬，中位約 1,270 萬（× 41.7 萬/坪）。',
 '(2) 交叉驗證（開價 − 建物殘值）：鋼骨主建物 40 坪採公設造價約 18 萬/坪、使用年限取鋼骨/鐵皮混合約 40 年、屋齡 20 年 → 殘值率 50% → 主建物殘值 ≈ 360 萬；鐵皮違建 35 坪（鐵皮類使用年限 10～15 年、屋齡已屆滿）殘值趨近 0，且屬拆除風險資產。',
 '  → 隱含土地價值＝1,680 −（360＋0）≈ 1,320 萬 → 隱含地價 ≈ 43.2 萬/坪，與市場中位 41.7 萬吻合：開價之土地定價屬市場公平值，無明显浮誇。',
 '(3) 40 年全折舊視角（保守下限）：若以鐵皮主結構年限 20～25 年看待（20 年屋齡＝殘值趨零），整户價值≈純土地＋重整價值，則合理買價區間回落至 1,050 ～ 1,300 萬。',
 '(4) 75 坪使用面的意義：使用面積對「土地利用價值（容積使用強度）」有加分（容積率 200% 下，30.55 坪土地法定樓地板上限約 61 坪，實際 75 坪意味加蓋已超額），超出部分是收入優勢而非受保護的產權價值——銀行估價照權狀 40 坪與合法土地計算，違建不計入貸款值，且有舉報拆除與地政/都更追徵風險。',
 '(5) 結論：#14 土地價值＝約 1,010 ～ 1,370 萬（中位 1,270 萬；每坪 33～45 萬、實登 30.552 坪）。',
 '  整户面：開價 1,680 萬隱含土地公平值（43 萬/坪）＋主建物殘值 360 萬；對照違建風險與無車位、4 米巷，議價空間來自建物（鐵皮翻新／拆除成本 100～200 萬等級），土地面折扣有限。',
 '  建議：調第二類謄本核對土地 30.552 坪之地號筆數與使用分區容積；確認增建是否含停車空間（掛牌無車位，但活巷可停）；若有都更/徵收疑慮，鐵皮部分追徵為負價值。',
]:
    story.append(Paragraph(esc(t), st_key if t.startswith(('(', '標的', '結構')) else st_body))
story.append(Paragraph('<link href="https://sale.591.com.tw/home/house/detail/2/20960525.html">新掛牌 https://sale.591.com.tw/home/house/detail/2/20960525.html（原 20869976 代碼已改掛）</link>', st_url))

# —— 二-1、建蔽容積 ——
story.append(Paragraph('二-1、#14 建蔽率／容積率估算', st_h2))
for t in [
 '【法定上限】依「擬定及變更高雄市鳳山細部計畫（第四次通盤檢討）」管制表，住宅區第三種＝建蔽率 50%／容積率 240%、第三之一種＝60%／240%；本標地周邊（仁愛段・四甲段，中心 1km 內）591 土地掛牌使用分區全部標示為「住三／住三之一」→ 本戶法定上限約為 建蔽率 50～60%、容積率 240%（確切分區以地號分區圖/謄本為準）。',
 '【現況・登記值】基地 30.552 坪（＝101.0 平方公尺；15 米面寬×僅約 6.7 米進深的淺狹基地）：登記容積率＝40.08÷30.552＝131%（僅用掉法定容積 240% 的約一半）；登記建蔽率＝主建物 35.671÷2 樓≈1 樓 17.8 坪÷30.552 ≈ 58%（若 1 樓配置較重則 60～65%），貼近住三系 50～60% 上限。',
 '【現況・實際使用值（含違建）】實際使用逾 75 坪 → 實際容積比＝75÷30.552 ≈ 245% 以上，已達/微超法定 240% 上限；頂樓鐵皮＋後院覆蓋等加蓋約 35 坪，等於把法定容積額度全部用罄。1 樓臨巷若全新建＋外推，實際使用建蔽率估 65～85%（超出部分含佔用退縮／頂蓋）。',
 '【重建視角】法定容積總量＝30.552×240% ≈ 73.3 坪：法律上登記僅 40 坪、仍有約 33 坪容積餘量（可重建至約 3 層）；但以現況 75 坪使用論已無增量——重建前須先排除違建，餘量才會釋放。',
 '（5 前項(4)修訂：法定容積應以住三 240% 計，30.55 坪土地法定樓地板上限約 73 坪（非先前假設之 200%/61 坪），實際 75 坪＝加蓋已超額的結論不變。）',
]:
    story.append(Paragraph(esc(t), st_key if t.startswith('【') else st_body))

# —— 三、正常銷售土地 ——
story.append(Paragraph(f'三、591 正常銷售・土地（鳳山／前鎮 5km 內，每坪開價最低前 {len(land)} 件）', st_h2))
story.append(Paragraph(esc('每坪開價由低到高；權狀坪以詳情頁登記面積為準。段地價＝同段近 3 年實價土地中位（n<3 未列）。'), st_note))
story.append(Paragraph(esc('11-07 剔除（委託人指正＋複查）：[20399912] 國有財產署土地（非私有）、[21077185] 權利地轉讓（僅使用權利）、[21087093] 加工出口區地上權（無土地所有權）、[20911786] 道路用地僅供容積移轉——4 件編號作廢，不重複使用；以每坪單價次低之私有完整所有權土地遞補 4 件（20719598／21167281／20775876／20454920）。另「前鎮高中商四 4,888 萬/88.33 坪」同地段複掛共 6 件，去重僅列 1 件。'), st_note))
segmed_short = {k: v for k, v in seg.items() if v['n'] >= 3}
import re
det_land = json.load(open(B + '/land_detail.json'))
cand_land = {c['url']: c for c in json.load(open(B + '/land_cand.json'))}
for i, x in enumerate(land, 1):
    v = det_land.get(x['url']) or {}
    du = (v.get('duan') or '').replace('段', '')
    ref = segmed_short.get(du)
    psrc = x.get('ping_src') or ''
    line = f'{i}. [{x["id"]}] {esc(x["title"])}｜{x["town"]}｜開價 {wan(x["price"])}｜權狀 {x["ping"]} 坪（{psrc}）'
    story.append(Paragraph(esc(line), st_item))
    story.append(Paragraph(esc(f'每坪開價 {x["unit"]:,.1f} 萬｜距中心 {x["km"]}km｜使用分區：{x.get("zone") or "未標"}｜土地類型：{x.get("ltype") or "未標"}｜段：{v.get("duan") or "—"}'), st_body))
    if x.get('note'):
        story.append(Paragraph(esc('複查：' + x['note']), st_ref))
    story.append(Paragraph(esc(f'道路：{x.get("grade") or "—"}｜最近主要道路：{x.get("main_road") or "—"}（約 {x.get("main_road_m","—")} 公尺）｜地址：{esc(x.get("addr") or "")}'), st_ref))
    if ref:
        story.append(Paragraph(esc(f'當地段地價參考（同段近3年實價中位）：{ref["med"]:,} 元/坪（n={ref["n"]}）'), st_ref))
    story.append(Paragraph(f'<link href="{x["url"]}">{x["url"]}</link>', st_url))

# —— 四、正常銷售透天 ——
story.append(Paragraph(f'四、591 正常銷售・透天（鳳山／前鎮 5km 內，每坪開價最低前 {len(house)} 件，樓層已複查）', st_h2))
story.append(Paragraph(esc('每坪開價由低到高；權狀坪為詳情頁 hid_area；總樓層>5 且僅佔一層者已排除。'), st_note))
for i, x in enumerate(house, 1):
    line = f'{i}. [{x["houseid"]}] {esc(x["title"][:34])}｜{x["town"]}｜開價 {wan(x["price"])}｜權狀 {x["ping"]} 坪｜每坪 {x["unit"]:,.1f} 萬'
    story.append(Paragraph(esc(line), st_item))
    fl = esc(str(x.get('floor') or ''))
    story.append(Paragraph(esc(f'形態：{x.get("shape") or "透天"}｜樓層 {fl}｜格局：{esc(str(x.get("lay") or ""))}｜屋齡：{x.get("age","—")} 年｜距中心 {x["km"]}km｜車位：{"有" if x.get("car") else "無"}'), st_body))
    story.append(Paragraph(esc(f'道路：{x.get("grade") or "—"}｜最近主要道路：{x.get("main_road") or "—"}（約 {x.get("main_road_m","—")} 公尺）｜地址：{esc(x.get("addr") or "")}'), st_ref))
    # 附近段地價
    near = sorted((hav((x['lat'], x['lng']), (v["lat"], v["lng"])), k)
                  for k, v in seg.items() if v['n'] >= 3 and v.get('lat'))
    if near:
        km0, k0 = near[0]
        v0 = seg[k0]
        story.append(Paragraph(esc(f'當地段地價參考（{k0}段 距此 {km0:.2f}km・近3年實價土地中位）：{v0["med"]:,} 元/坪（n={v0["n"]}）'), st_ref))
    u = x.get('url') or f'https://sale.591.com.tw/home/house/detail/2/{x["houseid"]}.html'
    story.append(Paragraph(f'<link href="{u}">{u}</link>', st_url))

# —— 五、法拍 ——
story.append(Paragraph('五、法拍標的（司法執行池 11-07 更新）', st_h2))
story.append(Paragraph(esc('鳳山／前鎮目前於池之全部法拍件如下；5 公里內屬「土地或透天」者 0 件，故本節無合法拍價清單：'), st_note))
why = {'五甲二路451巷3號地下一層之52': '汽停車位（附屬建物），非土地／透天',
       '永富市場魚攤位': '市場攤位（未保存登記建物），非標的類型',
       '鳳埤街69巷3號': '距中心 6.49km，超出 5km',
       '八德路二段145號九樓': '住宅大樓第 9 層，非透天；且距中心 6.23km',
       '鄭和路59號23樓': '住宅大樓第 23 層，非透天亦非土地',
       '赤山段635-1': '土地（赤山段）；赤山段以 591 同段掛牌定位距中心約 6.6km，超出 5km'}
for x in au:
    story.append(Paragraph(esc(f'{x["kind"]}｜{x["addr"]}｜拍次：{x["round"]}｜現況底價 {wan(x["floor_price"])}｜面積 {x["area_ping"] or "—"} 坪｜{'距中心 ' + str(x['km']) + 'km' if x['km'] else '段級定位'}｜排除：{next((r for k, r in why.items() if k in (x['addr'] or '')), '—')}'), st_ref))

story.append(Paragraph('六、方法與資料來源', st_h2))
for t in [
 '591 正常銷售：建物＝11-03/11-04 全量掃描池＋11-07 詳情頁覆核（權狀坪 hid_area、座標、掛牌標題）；土地＝11-04 全量掃描（鳳山／前鎮掛牌全量 119 件）＋11-07 詳情頁面積/段/使用分區/座標。',
 '法拍：法說會掃描池（高雄全市在池 504 件中高雄市 113 件）11-07 更新，地址門牌級定位算距離。',
 '實價登錄：内政部實價登錄近 3 年（土地 1,466 件、透天買賣 774 件經建材/屋齡/面積健全性過濾）。段級定位以 591 土地掛牌詳情頁座標建段質心（38 段）。',
 '道路分級：主要道路沿線點由門牌庫道路級定位生成（32 條），物件至道路折線最短距離；巷號分級以地址巷道編號。',
 '土地估值原則（11-07 修訂）：列入比較之土地以「私有、所有權完整、正常可建築」為必要條件——國有財產署土地、權利地轉讓（僅使用權利）、園區地上權、僅供容積移轉之道路用地、持分/共有等一律剔除，剔除件編號作廢、以次低單價合格件遞補；「出口區/園區」標題需複查係區內（國有，剔）或鄰近私有（留、標分區）；同地段同價同坪數複掛去重留 1 件；無臨路（袋地）、暫無水電、須協購通行權者僅供對照、其單價不作為區域行情。當地地價與 #14 估值分母取自實價登錄房地分離（產權移轉交易），本不受掛牌清單異常產權件影響。交付前以權利性質關鍵字掃描成品自查。',
 '本報告為估算參考，非鑑價報告；成交仍需實地核測與權調。',
]:
    story.append(Paragraph(esc('・' + t), st_note))

out = os.path.expanduser(f'~/HousePurchase/任務3E-鳳山自強一路-5km土地透天地價估算-20869976-{today}.pdf')
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=1.3*cm, rightMargin=1.3*cm, topMargin=1.2*cm, bottomMargin=1.2*cm,
                        title='任務3E 鳳山自強一路5km 地價估算', author='Hermes')
doc.build(story)
print('OK', out, os.path.getsize(out), 'bytes')
