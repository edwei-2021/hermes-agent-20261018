# 5A-1205 渲染：final_1205.json + sel_1205.json → TXT（純文字禁表格）＋ KML
import json, os, html

B = os.path.expanduser('~/Task5/data/t5a1205')
OUTDIR = os.path.expanduser('~/HousePurchase')
os.makedirs(OUTDIR, exist_ok=True)
final = json.load(open(f'{B}/final_1205.json'))
sel = json.load(open(f'{B}/sel_1205.json'))
A, Bk, st = final['A'], final['B'], final['stat']
sel_ids = set(s['id'] for s in sel)

def line_entry(s, idx, show_ratio=False):
    parts = [f"{idx}. [{s['id']}] {s.get('sec','')} {s.get('addr') or ''} {s.get('name') or ''}".rstrip()]
    head = line_entry_head = parts[0]
    det = [f"{s.get('floor','')}", f"{s.get('shape','')}", f"{s.get('room_txt') or ''}"]
    det = [x for x in det if x]
    det.append(f"{s.get('qz')}坪")
    det.append(f"{s['price']:g}萬")
    det.append(f"{s['up']:.1f}萬/坪")
    if s.get('age'):
        det.append(f"屋齡{s['age']}")
    if show_ratio and s.get('ratio') is not None:
        det.append(f"公設比{s['ratio']:g}%")
    if s.get('new'):
        det.append('【新掛】')
    L = [head, '   ' + ' | '.join(det)]
    if s.get('real'):
        r = s['real']
        L.append(f"   實價參考：{r['rad']}m內同型近2年 {r['n']}件 中位{r['med']}萬/坪（案號 {'、'.join(r['cases'])}）")
    if s.get('rent'):
        L.append(f"   小套房租金：{s['rent']['rad']}m內{s['rent']['n']}件 月租中位{s['rent']['med']:,}元")
    L.append(f"   https://sale.591.com.tw/home/house/detail/2/{s['id']}.html")
    return '\n'.join(L)

TXT = []
TXT.append('任務5A v7（1205全量重跑）— 台北市低單價公寓＋低公設比電梯物件')
TXT.append(f"產出日期：{st['date']}")
TXT.append(f"掃描基礎：591全市住宅出售列表池 {st['pool']:,} 件→六區（中正/大同/中山/松山/大安/信義）中古屋≤3000萬且≤115萬/坪 {2792:,} 件抓詳情；多邊形圈選後 {st['inframe']:,} 件（無座標跳過134件）")
TXT.append('公設比口徑：只認頁面直接標示值（591詳情 RatioRate ∪ housedb 頁面標示 聯集）；分解推算值一律標「推定」僅供參考、不入第二章門檻。')
TXT.append('實價橋接：內政部實價登陸近2年（113-12起）住宅型，同250m內同型（公寓/非公寓）取中位單價，不足3件放寬500m，附案號。')
TXT.append('租金參考：591分租/獨立套房/雅房 ≤10.5坪，300m內中位月租，不足3件放寬600m。')
TXT.append('')
TXT.append(f"【第一章】無電梯公寓・現況1至3樓・權狀≥20坪・每坪≤115萬・總價≤3000萬 —— {len(A)} 件（依每坪單價由低到高）")
TXT.append('')
for i, s in enumerate(A, 1):
    TXT.append(line_entry(s, i))
    TXT.append('')
TXT.append(f"【第二章】電梯建築（電梯大樓/華廈）・>15坪・2房以上・每坪≤115萬・直接公設比≤20% —— {len(Bk)} 件（依每坪單價由低到高）")
TXT.append('')
for i, s in enumerate(Bk, 1):
    TXT.append(line_entry(s, i, show_ratio=True))
    TXT.append('')

# 附錄二/三：從 sel 直接算
Bids = set(s['id'] for s in Bk)
base2 = [s for s in sel if s['up'] and s['up'] <= 115 and (s['qz'] or 0) > 15 and (s['room'] or 0) >= 2
         and (s.get('shape') or '') != '公寓' and s['id'] not in Bids]
gt20 = sorted([s for s in base2 if s['ratio'] is not None and s['ratio_src'] in ('page', 'housedb') and s['ratio'] > 20],
              key=lambda x: x['up'])
noratio = sorted([s for s in base2 if s['ratio_src'] not in ('page', 'housedb')], key=lambda x: x['up'])
TXT.append(f"【附錄二】符合第二章其他條件但直接公設比>20% —— {len(gt20)} 件（門檻外，依每坪單價排序）")
TXT.append('')
for i, s in enumerate(gt20, 1):
    TXT.append(line_entry(s, i, show_ratio=True))
    TXT.append('')
TXT.append(f"【附錄三】符合第二章其他條件但查無直接公設比 —— {len(noratio)} 件")
TXT.append('　（無直接值，不收錄；若詳情頁有推定值僅供參考，需人工查頁面確認）')
TXT.append('')
ests = [s for s in noratio if s.get('ratio_est')]
if ests:
    TXT.append(f'　其中 {len(ests)} 件有推定值可參考：')
    for s in ests[:30]:
        TXT.append(f"   [{s['id']}] {s.get('sec','')} {s.get('addr') or ''} 推定公設比約{s['ratio_est']:g}%（僅參考）")
    TXT.append('')
gone = final['gone']
gc = st['gone']
TXT.append(f"【附錄四】前次 1120 報告入選件追蹤 —— 本輪列表池消失共 {len(gone)} 件")
TXT.append(f"　其中已下架/刪除 {gc.get('已下架/刪除',0)} 件、下架 {gc.get('下架',0)} 件；另有 {gc.get('仍在售',0)} 件經覆核仍在售（591列表漏抓），已補抓詳情併回本章/第二章。")
TXT.append('')
TXT.append('　已下架/刪除清單：')
for g in gone:
    if g['status'].startswith('已下架') or g['status'].startswith('下架'):
        qz = f"{g['qz']}坪" if g.get('qz') else ''
        pr = f"{g['price']:g}萬" if g.get('price') else ''
        TXT.append(f"   [{g['id']}] {g.get('sec','')} {g.get('addr') or ''} {qz} {pr}（原{g['grp']}組）→ {g['status']}")
TXT.append('')
SY = final['SY']
nsa = sum(1 for s in SY if s['grp'] == 'SY-A')
TXT.append(f"【附錄五】信義房屋Ⓢ對照（12-05 重掃新池，六區、≤3000萬、≤115萬/坪 粗篩） —— {len(SY)} 件（公寓型 {nsa}／電梯型 {len(SY)-nsa}）")
TXT.append('　（僅 listing 對照；坪數=權狀、單價=總價÷權狀，無樓層/公設比欄位，需點連結看）')
TXT.append('')
for i, s in enumerate(SY, 1):
    TXT.append(f"{i}. [{s['id']}] {s['grp']} {s['sec']} {s['addr'] or ''} {s['area']:g}坪 | {s['price']:g}萬 | {s['up']}萬/坪 | 屋齡{s.get('age') or ''}")
    TXT.append(f"   {s['url']}")
TXT.append('')
TXT.append('【備註】')
TXT.append('・多邊形 Z1（中山/大同/大直/松山）、Z2（中山小框）、Z3（松山南三角）沿用 v6.1 正典。')
TXT.append('・第一章新掛判定＝上架7日內（11-28後）標【新掛】。')
TXT.append('・591 詳情為即時價；實價案號可至內政部實價登陸入口站 query 欄查證。')
txt_path = f'{OUTDIR}/任務5A-台北市低價公寓與低公設電梯-1205重跑-{st["date"]}.txt'
open(txt_path, 'w', encoding='utf-8').write('\n'.join(TXT))
print('TXT →', txt_path, len(TXT), '行')

# KML
Z = {
 'Z1': [(25.066662,121.517459),(25.066662,121.568273),(25.031537,121.568273),(25.031537,121.514722)],
 'Z2': [(25.031537,121.519214),(25.031537,121.537542),(25.025612,121.537542),(25.025612,121.519214)],
 'Z3': [(25.02665466,121.52205063),(25.02456935,121.55288016),(25.01130116,121.53719062)],
}
def esc(t):
    return html.escape(str(t or ''), quote=False)
def pm(name, desc, lat, lng, style):
    return (f'<Placemark><name>{esc(name)}</name><description>{esc(desc)}</description>'
            f'<styleUrl>{style}</styleUrl><Point><coordinates>{lng},{lat},0</coordinates></Point></Placemark>')

k = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>任務5A 1205重跑</name>',
     '<Style id="a"><IconStyle><color>ff00d000</color><scale>1.0</scale></IconStyle></Style>',
     '<Style id="b"><IconStyle><color>ffff7000</color><scale>1.0</scale></IconStyle></Style>',
     '<Style id="z"><LineStyle><color>80808080</color><width>2</width></LineStyle></Style>']
for zn, pts in Z.items():
    co = ' '.join(f'{p[1]},{p[0]},0' for p in list(pts) + [pts[0]])
    k.append(f'<Placemark><name>{zn}</name><styleUrl>#z</styleUrl><Polygon><outerBoundaryIs><LinearRing><coordinates>{co}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>')
k.append('<Folder><name>第一章 公寓（低單價）</name>')
for s in A:
    if s.get('lat'):
        d = f"{s.get('sec','')} {s.get('addr','')} {s.get('name','')} | {s.get('floor','')} {s.get('shape','')} | {s.get('qz')}坪 {s['price']:g}萬 {s['up']:.1f}萬/坪"
        if s.get('real'):
            d += f" | 實價中位{s['real']['med']}萬/坪({s['real']['n']}件)"
        d += f" | https://sale.591.com.tw/home/house/detail/2/{s['id']}.html"
        k.append(pm(f"A{s['id']} {s.get('name') or s.get('sec','')}", d, s['lat'], s['lng'], '#a'))
k.append('</Folder><Folder><name>第二章 電梯低公設比≤20%</name>')
for s in Bk:
    if s.get('lat'):
        d = f"{s.get('sec','')} {s.get('addr','')} {s.get('name','')} | {s.get('floor','')} {s.get('shape','')} 公設比{s.get('ratio'):g}% | {s.get('qz')}坪 {s['price']:g}萬 {s['up']:.1f}萬/坪"
        if s.get('real'):
            d += f" | 實價中位{s['real']['med']}萬/坪({s['real']['n']}件)"
        d += f" | https://sale.591.com.tw/home/house/detail/2/{s['id']}.html"
        k.append(pm(f"B{s['id']} {s.get('name') or s.get('sec','')}", d, s['lat'], s['lng'], '#b'))
k.append('</Folder></Document></kml>')
kml_path = f'{OUTDIR}/任務5A-出售案-1205重跑-{st["date"]}.kml'
open(kml_path, 'w', encoding='utf-8').write('\n'.join(k))
print('KML →', kml_path)
