#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import pickle, re, math, json
DATE='2026-10-29'
G=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
FAC=G['fac2']; H=G['H']; L=G['L']
def hav(a,b):
    la1,lo1=math.radians(a[0]),math.radians(a[1])
    la2,lo2=math.radians(b[0]),math.radians(b[1])
    return 6371*2*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))
def facs(pt, n=4):
    ds=sorted(((hav(pt,(f[0],f[1])),k) for k,f in FAC.items()))
    return '、'.join(f'{k} {d:.1f}km' for d,k in ds[:n])
RR=json.load(open('/home/kevin/.hermes/cache/scratch/rent_refs.json'))
Hh,Ll=pickle.load(open('/home/kevin/.hermes/cache/scratch/lvr_ks.pkl','rb'))
def rent_cell(k):
    v=RR.get(k) or {}
    parts=[]
    if v.get('whole'): parts.append('整層：'+'；'.join(v['whole']))
    if v.get('suite'): parts.append('分租：'+'；'.join(v['suite']))
    return '　'.join(parts) or '（同路段近期無租賃成交）'
def supply_cell(k):
    v=RR.get(k) or {}
    return f"{v.get('supply','?')}筆(整層{v.get('szh','?')}/套房{v.get('stf','?')}/雅房{v.get('sya','?')})；區租賃成交近12月{v.get('d12','?')}筆"
def near_h(t):
    road=t.get('road') or ''
    base=re.sub(r'\d+巷.*$','',road)
    try: age=int(t.get('yr') or 0)
    except: age=0
    cands=[]
    for r in Hh:
        if r['_dist']!=t['dist']: continue
        a=r.get('土地位置建物門牌','')
        if base and base not in a: continue
        if not (t['ping']*0.6<=r['_ping']<=t['ping']*1.4): continue
        if age and r.get('_yr'):
            ty=2026-r['_yr']
            if abs(ty-age)>15: continue
        cands.append(r)
    cands.sort(key=lambda r:r['_date'], reverse=True)
    return cands[:3]
def near_l(t):
    m=re.search(r'([\u4e00-\u9fa5]{2,4}段)', t.get('title') or '')
    sec=m.group(1) if m else None
    cands=[]
    for r in Ll:
        if r['_dist']!=t['dist']: continue
        a=r.get('土地位置建物門牌','')
        if sec and sec not in a: continue
        if not (t['ping']*0.4<=r['_ping']<=t['ping']*1.6): continue
        cands.append(r)
    cands.sort(key=lambda r:r['_date'], reverse=True)
    return cands[:3]
def fmt(r, kind):
    a=re.sub(r'^高雄市[^區]{1,4}區','',r.get('土地位置建物門牌',''))
    a=a.translate(str.maketrans('０１２３４５６７８９','0123456789'))
    tot=int(r['總價元'])/10000
    return f"{a} {r['_ping']}坪 {tot:.0f}萬（{r['_unit']}萬/坪，{r['_date'][:7]}"+(f"，屋齡{2026-r['_yr']}年" if kind=='H' and r.get('_yr') else '')+"）"
out=[f"# 高雄市 銷售中標的 × 實價登錄比較（修訂版） {DATE}","",
"規則：房屋＝開價≤**2000萬**、離主路≤50米（屋齡≥40 年標註）；土地＝建地、開價≤**1500萬**（農地/持分/共有/道路用地已排除）。",
"每筆為**銷售中**標的（含開價總價），對照同路段/同地段、同面積條件的最近 3 筆實價成交（含總價）。",
"附近重要設施＝直線距離，共 17 處（科學園區/工業區/台積電廠/景點/交通樞紐，見第三节）。",
"租金參考＝同路段、同建物型態、面積±40% 的最近 3 筆**租賃實價成交**（月租總額）；分租（大樓套房/公寓套房/透天套房/雅房）另列，坪數為分租坪數、單價不可與整層直接比較。",
"5km招租量＝591租屋網目前**在售**盤（直線5公里內，含跨區），依整層/套房/雅房分類；「區租賃成交近12月」為該區租賃實價筆數＝居住需求強度。",
"實價來源：內政部實價登錄 Open Data 2023Q4–2026Q3（高雄市 122,538 筆；租賃 64,556 筆）。金額單位：萬台幣（租金為元/月）。","",
"## 一、銷售中房屋 × 附近實價成交","",
"| # | 行政區 | 路段 | 坪數 | 開價總價 | 開價單價/坪 | 屋齡 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 租金參考(租賃實價) | 5km招租量/租賃熱度 | 連結 |",
"|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i,t in enumerate(H,1):
    deals=near_h(t)
    ds='；'.join(fmt(r,'H') for r in deals) or f"（{t['dist']}同路段近期無成交）"
    fl='、'.join(t.get('flags') or [])
    age=str(t.get('yr',''))+(f'（{fl}）' if fl else '')
    out.append(f"| H{i} | {t['dist']} | {t.get('road') or t.get('name','')} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {age} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {rent_cell('H'+str(i))} | {supply_cell('H'+str(i))} | {t['url']} |")
out+=["","## 二、銷售中土地 × 附近實價成交","",
"| # | 行政區 | 標題 | 坪數 | 開價總價 | 開價單價/坪 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 5km招租量/租賃熱度 | 連結 |",
"|---|---|---|---|---|---|---|---|---|---|"]
for i,t in enumerate(L,1):
    deals=near_l(t)
    ds='；'.join(fmt(r,'L') for r in deals) or f"（{t['dist']}同地段近期無成交）"
    out.append(f"| L{i} | {t['dist']} | {(t.get('title') or '')[:38]} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {supply_cell('L'+str(i))} | {t['url']} |")
out+=["","## 三、重要設施座標一覽","",
"| 設施 | 位置（OSM/公開地址匹配） |","|---|---|"]
for k,v in FAC.items():
    out.append(f"| {k} | {v[2][:50]} |")
out+=["","## 四、警示與備註",
"- 折價%＝開價單價 vs 該行政區掛牌中位數；偏離大者先查物件瑕疵（屋齡、巷弄、西曬、頂層、海砂）。",
"- **L1 小港 292.7 坪 2.1萬/坪**、**L4 林園 321 坪 2.5萬/坪**：單價不到當地中位數 1/4，必查道路聯接性（無臨路/袋地）、分區（保护区/農業區混掛）。",
"- **L5 小港大坪頂「預計整體開發」**：整體開發區出讓前建照受限、可能被徵收，持有成本高，僅適合長期布局。",
"- **L9 左營 32.7萬/坪、L10 前金 36.6萬/坪**：總價低但單價不低（小基地、地段溢價），「折價」是相對全區中位數，非絕對便宜。",
"- 房屋多為 30–44 年公寓/透天（表內已標屋齡），獲利邏輯是「低於區域中位＋都更/整層收租」，非新屋增值。",
"- 土地座標多以行政區中心或路段匹配，設施直線距離誤差可達數公里；房屋以路段定位較準。",
"- 租金僅供參考：租賃實價之坪數為登記面積（含陽台/車位比例不一），月租總額比每坪單價可靠；分租（套房/雅房）每坪單價天然偏高，勿與整層混比。",
"- 5km招租量是**供給端**（在售租盤），區租賃成交近12月是**需求端**（實際成交）；兩邊都低＝當地居住需求弱（如茄萣、梓官），買來收租的變現性要保守估。",
"- 本檔為 2026-10-28 版修訂：房屋上限 3000→2000 萬、土地 3000→1500 萬、新增附近設施距離欄、實價對照改為銷售中標的（含總價）。舊版檔保留。"]
p=f'/home/kevin/HousePurchase/高雄市-獲利標的-實價登錄比較-{DATE}.md'
open(p,'w').write('\n'.join(out))
import os; print('WROTE', p, os.path.getsize(p), 'bytes')
