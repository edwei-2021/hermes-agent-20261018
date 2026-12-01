# 共同任務1110A 報告產生器（分級 + PDF）
import json,re,os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
FN='/mnt/c/Windows/Fonts'
pdfmetrics.registerFont(TTFont('MSJH',f'{FN}/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSJH-B',f'{FN}/msjhbd.ttc',subfontIndex=0))
pdfmetrics.registerFontFamily('MSJH',normal='MSJH',bold='MSJH-B')
stT=ParagraphStyle('t',fontName='MSJH-B',fontSize=14,leading=20,spaceAfter=3)
stH=ParagraphStyle('h',fontName='MSJH-B',fontSize=11,leading=16,spaceBefore=8,spaceAfter=3,textColor=HexColor('#1a4a8a'))
stB=ParagraphStyle('b',fontName='MSJH',fontSize=8.2,leading=12.5)
stS=ParagraphStyle('s',fontName='MSJH',fontSize=7.3,leading=10.5,textColor=HexColor('#444444'))
stL=ParagraphStyle('l',fontName='MSJH',fontSize=6.8,leading=9.5,textColor=HexColor('#1155cc'))
core=json.load(open('/home/kevin/Task5/data/t5a1120/1110a1120_matched.json',encoding='utf-8'))
def norm(s): return re.sub(r'[\s（）()【】\[\]]','',''+str(s)).replace('臺','台')
# --- 建築名比對（S級）
def buildnames(cname):
    out=[]
    for m in re.findall(r'[（(]([^（）()]{2,18})[)）]',cname):
        if re.search(r'大廈|大樓|住宅|社區|廣場|街屋|商城',m): out.append(m)
    return out
for t in core:
    tn=norm(t.get('name') or '')
    t['name_hits']=[]
    for c in (t.get('case_hits') or [])+(t.get('case_near') or []):
        for bn in buildnames(c['name']):
            if norm(bn) and tn and (norm(bn) in tn or tn in norm(bn)):
                t['name_hits'].append({'case':c,'bn':bn}); break
# --- 分級
def age_of(t):
    a=t.get('age')
    try: a=int(str(a)[:4])
    except Exception: return None
    return a if 1900<a<2030 else None
for t in core:
    t['build_age']=age_of(t)
    if t['name_hits']: t['tier']='S'
    elif t.get('case_hits'): t['tier']='A'
    elif t.get('ua_hits'): t['tier']='B'
    elif any(h['lv']=='巷級' for k,v in (t.get('txt_hits') or {}).items() for h in v): t['tier']='C'
    elif t.get('case_near'): t['tier']='D'
    else: t['tier']='E'
import collections
cnt=collections.Counter(t['tier'] for t in core)
TIER_TXT={
 'S':'S級｜疑似同一建物已在核定都更程序：591社區名與核定案件名稱中的建築名相同。仍須調土地登記與核定公文確認地號涵蓋。',
 'A':'A級｜同段同小段有核定都更案件：案件名稱的段小段與標的坐落段相同。是否屬「…等N筆」涵蓋範圍，需以地號（登記謄本）確認。',
 'B':'B級｜位於政府公告都市更新地區範圍內（115年都更處矢量圖 都市更新地區範圍 圖層判定）。適用7599加速程序：範圍內＋可計面積≥2000㎡＋所有权人意願75%。',
 'C':'C級｜巷級文件證據：都更審議紀錄/列管名單文字出現同一「路+巷」，表示該巷有都更或危險建物處理痕跡。需開檔細核。',
 'D':'D級｜段級周邊都更活動：同一級段（不同小段）有核定案件，表示整合風氣已起，但與標的直接關聯未证实。',
 'E':'E級｜一般老公寓潛在：未命中上述軌道。屋齡≥30年者另具危老重建資格（独立於都更的另一途徑）。'}
SRC={'twur':'https://twur.nlma.gov.tw/zh/urban/rebuild/0',
     'twurq':'https://twur.nlma.gov.tw/zh/search?search_id=2',
     'upis':'https://webgis.udd.gov.taipei/upis_v2/',
     'uro':'https://uro.gov.taipei/','prog':'https://gis.uro.taipei/r_progress.aspx',
     'r04':'https://uro.gov.taipei/cp.aspx?n=BB5DBFD036524472',
     'r05':'https://uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924',
     'r12':'https://cmo.gov.taipei/cp.aspx?n=4B7B63655A6565E9',
     'r06':'https://www.gov.taipei/News_Content.aspx?n=F0DDAF49B89E9413&s=2702403D18C5C308&sms=72544237BBE4C5F6'}
def P(x,fmt='{:,.0f}萬'):
    try: return fmt.format(float(x))
    except Exception: return '—'
story=[Paragraph('共同任務1110A｜台北市三區域公寓（任務5A最新版）都更可能性與狀態查核',stT),
Paragraph('基準日 2026-11-10。標的池＝任務5A v3 全部 176 件：主清單132（一般119＋小公寓13）＋查證43＋法拍進行中1。五軌查核：①內政部國土署核定案件表（ALT01，707北市案）②北市都更處矢量圖「都市更新地區範圍」332多邊形圈選 ③都更審議紀錄1,210份文字 ④公辦公開案件19篇 ⑤海砂屋/危老列管名單66份。地段號以北市 historygis 地籍段圖層點查詢取得（175/176件）。',stB),
Paragraph(f"分級結果：S {cnt['S']}｜A {cnt['A']}｜B {cnt['B']}｜C {cnt['C']}｜D {cnt['D']}｜E {cnt['E']}",stH),
Paragraph('誠實聲明：本查核為研究性訊號盤點，非都更機率預測。未命中公開案件＝pending（民辦整合可能無公開痕跡），不代表不會都更。591地址僅到巷，段號雖已查出，但「是否屬核定案件等N筆地號範圍」必須以土地登記謄本覆核——這是本報告最大的共同未知。',stB)]
def item_block(t):
    g={'main':'主清單','verify':'查證','auction':'法拍'}[t['grp']]
    head=f"5A-{t['id']}（{g}）｜{t['addr']}｜{t.get('name') or ''}｜總價 {P(t.get('price'))}｜屋齡 {t.get('build_age') or '—'}｜地段號 {t.get('sect') or '未詳'}"
    out=[Paragraph(head,stB)]
    for nh in t['name_hits']:
        out.append(Paragraph(f"◆核定案件名稱含建築名「{nh['bn']}」：{nh['case']['name']}（核定 {nh['case']['yr']}，實施者 {nh['case']['agent']}）→ 高度疑似同一建物已在程序，調謄本確認",stS))
    for c in (t.get('case_hits') or [])[:4]:
        out.append(Paragraph(f"●同段小段核定案：{c['name']}｜核定 {c['yr']}｜{c['agent']}",stS))
    for h in (t.get('ua_hits') or [])[:3]:
        out.append(Paragraph(f"●在公告更新地區內：{h['PLANDES']}（案號 {h['PROJNUM']}，層級 {h['PLANLEV']}）",stS))
    seen=set()
    for k,v in (t.get('txt_hits') or {}).items():
        for h in v:
            if h['lv']!='巷級' or h['file'] in seen: continue
            seen.add(h['file'])
            out.append(Paragraph(f"●{k}文件出現本巷：{os.path.basename(h['file'])[:52]}",stS))
    if t['tier']=='D' and t.get('case_near'):
        cns='；'.join(f"{c['name'][:34]}({c['yr']})" for c in t['case_near'][:2])
        out.append(Paragraph(f"●同段級核定案活動：{cns}…共{len(t['case_near'])}筆(上限8)",stS))
    if t['tier']=='E':
        wl='屋齡≥30年，具危老重建資格（另一途徑）' if (t.get('build_age') and 2026-t['build_age']>=30) else '屋齡未達危老30年門檻或未知'
        out.append(Paragraph(f"●{wl}；五軌皆未命中→公開訊號 pending",stS))
    lk=[]
    if t.get('url'): lk.append(('591物件',t['url']))
    if t.get('lat'): lk.append(('地圖定位',f"https://maps.google.com/?q={t['lat']},{t['lng']}"))
    if t['tier'] in ('S','A','D'): lk+=[('國土署核定案表',SRC['twur']),('案件字查詢',SRC['twurq'])]
    if t['tier']=='B': lk+= [('北市都計地理資訊UPIS',SRC['upis']),('更新地區公告',SRC['r06']),('都更處案件進度',SRC['prog'])]
    if t['tier']=='C': lk+= [('都更審議紀錄',SRC['r04']),('危老列管名單',SRC['r12'])]
    if lk:
        out.append(Paragraph('　'.join(f'<a href="{u}">{lab}</a>' for lab,u in lk),stL))
    return out
for tier in ('S','A','B','C','D'):
    items=[t for t in core if t['tier']==tier]
    if not items: continue
    story.append(PageBreak())
    story.append(Paragraph(f'{tier}級（{len(items)}件）',stH))
    story.append(Paragraph(TIER_TXT[tier],stS))
    for t in sorted(items,key=lambda x:-(x.get('price') or 0)):
        story+=item_block(t); story.append(Spacer(1,3))
# E 級彙總表
story.append(PageBreak())
story.append(Paragraph(f'E級｜一般老公寓潛在（{cnt["E"]}件）',stH))
story.append(Paragraph(TIER_TXT['E'],stS))
tab=[['編號','行政區','地址','社區','總價','屋齡','地段號']]
for t in sorted([x for x in core if x['tier']=='E'],key=lambda x:(x['district'],-(x.get('price') or 0))):
    tab.append([f"5A-{t['id']}",(t.get('district') or '').replace('台北市',''),(t.get('addr') or '').replace('台北市',''),
                (t.get('name') or '')[:12],P(t.get('price')),str(t.get('build_age') or '—'),t.get('sect') or ''])
ts=TableStyle([('FONT',(0,0),(-1,-1),'MSJH',6.2),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#ffffff'),HexColor('#f2f6fb')]),
               ('GRID',(0,0),(-1,-1),0.3,HexColor('#cccccc')),('VALIGN',(0,0),(-1,-1),'TOP')])
tb=Table(tab,colWidths=[52*mm/4,13*mm/4,58*mm/4,30*mm/4,16*mm/4,12*mm/4,28*mm/4],repeatRows=1)
tb.setStyle(ts); story.append(tb)
# 附錄
story.append(PageBreak())
story.append(Paragraph('附錄｜方法、來源與未知/困難',stH))
appendix=[
 '五軌查核與來源：',
 '1. 核定案件＝內政部國土署都更入口網 核定重建117頁＋整建維護16頁（北市707案）：'+SRC['twur'],
 '2. 更新地區矢量圖＝台北市都更處 UPIS 地理資訊網 圖資服務 UrbanPlan2/PlanTheme L0「都市更新地區範圍」332筆（本機圈選）；入口：'+SRC['upis'],
 '3. 都更審議紀錄文字 1,210 份（本機 pool R04）：'+SRC['r04'],
 '4. 公辦公開案件 19 篇（pool R05）：'+SRC['r05'],
 '5. 海砂屋/列管名單 66 份（pool R12）：'+SRC['r12'],
 '6. 地段號＝北市 historygis 地籍段圖層（Urban/Land）點查詢，175/176 件取得；坐標沿用任務5A 591詳情頁內嵌定位。',
 '',
 '共同未知與困難：',
 'a) 591地址只到巷→段號已查出但無地號，無法程序內確認標的是否在核定案「等N筆」範圍（需登記謄本，付費申辦一件約100元）。',
 'b) 更新地區公告內仍需自行確認可計面積≥2000㎡與75%意願門檻，公告範圍不等於已啟動。',
 'c) 民辦整合前期（尚未報件）無公開紀錄，查核不到不等於不存在。',
 'd) 法拍件（5A-AUC21088776 新生南路一段140巷9號）591明細查無定位，段號未取得，需登記謄本補位。',
 'e) 危老為另一途徑（屋齡30年＋危險評估或88/921前後…),本報告僅標記資格，未逐件評估構造。',
 'f) 案件進度逐案狀態（審議中/核定/施工中）需以 案件字查詢 '+SRC['twurq']+' 或 '+SRC['prog']+' 逐案复核。']
for a in appendix:
    story.append(Paragraph(a.replace(' ',' ') if a else '&nbsp;',stS))
out='/home/kevin/HousePurchase/共同任務1110A-台北市三區域公寓-都更可能性與狀態查核-2026-11-10.pdf'
SimpleDocTemplate(out,pagesize=A4,leftMargin=13*mm,rightMargin=13*mm,topMargin=12*mm,bottomMargin=12*mm).build(story)
json.dump(core,open('/home/kevin/Task5/data/t5a1120/1110a1120_tiered.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('分級:',dict(cnt)); print('PDF:',out,os.path.getsize(out),'bytes')
