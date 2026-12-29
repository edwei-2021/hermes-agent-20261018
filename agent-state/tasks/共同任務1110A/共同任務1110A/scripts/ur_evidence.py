# 1110A 線索證據附錄：所有有線索標的（A/B/C/D 73件）逐條線索＋檔案＋連結
import json,re,csv,os,html
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
FN='/mnt/c/Windows/Fonts'
pdfmetrics.registerFont(TTFont('MSJH',f'{FN}/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('MSJH-B',f'{FN}/msjhbd.ttc',subfontIndex=0))
pdfmetrics.registerFontFamily('MSJH',normal='MSJH',bold='MSJH-B')
stH=ParagraphStyle('h',fontName='MSJH-B',fontSize=10.5,leading=15,spaceBefore=7,spaceAfter=2,textColor=HexColor('#1a4a8a'))
stT=ParagraphStyle('t',fontName='MSJH-B',fontSize=14,leading=19,spaceAfter=4)
stB=ParagraphStyle('b',fontName='MSJH',fontSize=8,leading=12)
stL=ParagraphStyle('l',fontName='MSJH',fontSize=6.8,leading=9.5,textColor=HexColor('#1155cc'))
def norm(s): return re.sub(r'[\s（）()【】\[\]]','',''+str(s)).replace('臺','台')

POOL='/mnt/d/h-data/ur-pool'
t=json.load(open('/home/kevin/共同任務1110A/data/1110a_tiered.json',encoding='utf-8'))

# --- ALT01 案件名 → 來源頁檔案+URL
print('建 ALT01 案件→頁 索引...')
name_page={}
for key in ('rebuild','renovate'):
    d=f'{POOL}/ALT01_國土署核定案件/{key}'
    for fn in sorted(os.listdir(d)):
        m=re.search(r'_p(\d+)\.html',fn)
        if not m: continue
        p=int(m.group(1))
        tx=norm(html.unescape(open(f'{d}/{fn}',encoding='utf-8',errors='ignore').read()))
        url=f'https://twur.nlma.gov.tw/zh/urban/{key}/0?page={p}'
        for lead in [x for i in t for x in (i.get('case_hits') or [])+(i.get('case_near') or [])]:
            nk=norm(lead['name'])[:16]
            if nk and nk in tx and lead['name'] not in name_page:
                name_page[lead['name']]=(f'{key}/{fn}',url)
print('ALT01 已對應案件數:',len(name_page))

# --- R04/R12 檔案 → 原始URL（manifest）
furl={}
for r in csv.DictReader(open(f'{POOL}/manifest.csv',encoding='utf-8')):
    if r.get('path'): furl[r['path']]=r['url']

UAQ='https://www.historygis.udd.gov.taipei/arcgis/rest/services/UrbanPlan2/PlanTheme/MapServer/0/query?where=PROJNUM%3D%27{s}%27&outFields=*&f=html'
UPIS='https://webgis.udd.gov.taipei/upis_v2/'
tw='今日'
doc=SimpleDocTemplate('/home/kevin/HousePurchase/共同任務1110A-線索證據附錄-2026-11-10.pdf',pagesize=A4,
    leftMargin=14*mm,rightMargin=14*mm,topMargin=14*mm,bottomMargin=14*mm)
el=[Paragraph(f'共同任務1110A 線索證據附錄｜{tw}',stT),
 Paragraph('凡報告中列有都更線索之標的（A19＋B10＋C4＋D40＝73 件），逐條列出線索內容、本機檔案與可查核來源連結。ALT01＝國土署都市更新核定案件清單（本機存檔 133 頁）；更新地區＝北市 UPIS 歷史GIS 圖層；文字＝都更審議紀錄/危老列管原始 PDF。',stB)]
order={'A':0,'B':1,'C':2,'D':3}
pop=sorted([i for i in t if i['tier'] in order],key=lambda i:(order[i['tier']],-(i['price'] or 0)))
for i in pop:
    el.append(Paragraph(f"5A-{i['id']}｜{i['addr']}｜{i.get('sect') or '段號未取'}｜分級 {i['tier']}",stH))
    for c in (i.get('case_hits') or [])+(i.get('case_near') or []):
        fp,u=name_page.get(c['name'],('(頁碼未對應)', 'https://twur.nlma.gov.tw/zh/urban/rebuild/0'))
        typ='重建' if c['type']=='rebuild' else '整建維護'
        el.append(Paragraph(f"核定案線索（{c.get('lv','同段同小段')}）：{c['name']}｜核定 {c['yr']}｜實施者 {c['agent']}｜{typ}｜本機檔案 {POOL}/ALT01_國土署核定案件/{fp}",stB))
        pm=re.search(r'_p(\d+)',fp)
        el.append(Paragraph(f'<link href="{u}">原網頁（twur.nlma.gov.tw 列表第{pm.group(1) if pm else "?"}頁）</link>',stL))
    for h in (i.get('ua_hits') or []):
        s=h.get('PROJNUM') or ''
        import datetime as _dt
        v=h.get('PLANDATE')
        pdt=_dt.datetime.utcfromtimestamp(v/1000).strftime('%Y-%m-%d') if isinstance(v,(int,float)) else str(v or '')[:10]
        el.append(Paragraph(f"更新地區線索：案號 {s}｜{h.get('PLANDES','')}｜公告 {pdt}｜等級 {h.get('PLANLEV','')}",stB))
        el.append(Paragraph(f'<link href="{UAQ.format(s=s)}">官方圖層屬性查詢（historygis ArcGIS 直接列出此案全部欄位）</link>',stL))
        el.append(Paragraph(f'<link href="{UPIS}">UPIS -map 視覺確認（圖層：都市更新→劃定都市更新地區）</link>',stL))
    for tag,hs in (i.get('txt_hits') or {}).items():
        for h in hs:
            p=h['file']; u=furl.get(p,'(來源URL未記錄)')
            el.append(Paragraph(f"文字線索（{h['lv']}・{tag}）：本機檔案 {p}",stB))
            el.append(Paragraph(f'<link href="{u}">原始檔案下載（市府原始網址）</link>',stL))
doc.build(el)
import pypdf
r=pypdf.PdfReader('/home/kevin/HousePurchase/共同任務1110A-線索證據附錄-2026-11-10.pdf')
n=sum(len((p.extract_text() or '')+(p.extract_text() or '').replace(' ','')) for p in r.pages)
tot=0
for pg in r.pages:
    for a in (pg.get('/Annots') or []):
        o=a.get_object()
        if str(o.get('/A',{}).get('/S'))=='/URI': tot+=1
print('附錄頁數:',len(r.pages),'| 連結註解:',tot,'| 標的數:',len(pop))
# 20544777 三案明細直接輸出
x=[i for i in t if str(i['id'])=='20544777'][0]
for c in (x.get('case_near') or []):
    fp,u=name_page.get(c['name'],('?','?'))
    print(c['yr'],'|',c['name'],'|',c['agent'],'|',c['lv'],'|',u)
