#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# v3 報告：房屋限大樓/透天；土地分建地5＋其他土地5；含租賃參考
import pickle, re, math, json, os
DATE='2026-10-29'
G=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v3.json'))
FAC=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))['fac2']
H,LB,LO=G['H'],G['LB'],G['LO']
RR=json.load(open('/home/kevin/.hermes/cache/scratch/rent_refs_v3.json'))
Hh,Ll=pickle.load(open('/home/kevin/.hermes/cache/scratch/lvr_ks.pkl','rb'))
def hav(a,b):
    p=math.pi/180
    x=math.sin((b[0]-a[0])*p/2)**2+math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 2*6371*math.asin(math.sqrt(x))
def facs(pt,n=4):
    ds=sorted(((hav(pt,(f[0],f[1])),k) for k,f in FAC.items()))
    return '、'.join(f'{k} {d:.1f}km' for d,k in ds[:n])
def rent_cell(k):
    v=RR.get(k) or {}
    parts=[]
    if v.get('whole'): parts.append('整層：'+'；'.join(v['whole']))
    if v.get('suite'): parts.append('分租：'+'；'.join(v['suite']))
    return '　'.join(parts) or '（同路段近期無租賃成交）'
def supply_cell(k):
    v=RR.get(k) or {}
    s=v.get('supply',0)
    txt=f"{s}筆(整層{v.get('szh','?')}/套房{v.get('stf','?')}/雅房{v.get('sya','?')})" if s else '5km內無在售租盤'
    return f"{txt}；區租賃成交近12月{v.get('d12','?')}筆"
def ltype(t):
    ti=t.get('title') or ''
    if '山坡' in ti or '坡地' in ti: return '山坡地'
    if '林' in ti and '農' not in ti: return '林地'
    if re.search(r'農|田|旱|牧|果園|竹|茶',ti): return '農地'
    return '建地'
def is_build_deal(r):
    u=(r.get('都市土地使用分區') or '')+(r.get('非都市土地使用編定') or '')
    return bool(re.search(r'住|商|建築用地',u))
def is_farm_deal(r):
    u=(r.get('都市土地使用分區') or '')+(r.get('非都市土地使用編定') or '')
    return bool(re.search(r'農|林|牧|養殖',u))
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
    cands.sort(key=lambda r:r['_date'],reverse=True)
    return cands[:3]
def near_l(t,group):
    m=re.search(r'([\u4e00-\u9fa5]{2,4}段)', t.get('title') or '')
    sec=m.group(1) if m else None
    ok=is_build_deal if group=='B' else is_farm_deal
    cands=[]
    for r in Ll:
        if r['_dist']!=t['dist'] or not ok(r): continue
        a=r.get('土地位置建物門牌','')
        if sec and sec not in a: continue
        if not (t['ping']*0.4<=r['_ping']<=t['ping']*1.6): continue
        cands.append(r)
    cands.sort(key=lambda r:r['_date'],reverse=True)
    return cands[:3]
def fmt(r,kind):
    a=re.sub(r'^高雄市[^區]{1,4}區','',r.get('土地位置建物門牌','')).translate(str.maketrans('０１２３４５６７８９','0123456789'))
    tot=int(r['總價元'])/10000
    return f"{a} {r['_ping']}坪 {tot:.0f}萬（{r['_unit']}萬/坪，{r['_date'][:7]}"+(f"，屋齡{2026-r['_yr']}年" if kind=='H' and r.get('_yr') else '')+"）"
out=[f"# 高雄市 銷售中標的 × 實價登錄比較（修訂 v3） {DATE}","",
"規則（本版更新）：房屋＝**限電梯大樓/華廈/透天厝**（公寓已排除）、開價≤**2000萬**、屋齡<50（≥40 標註）；土地＝開價≤**1500萬**，**建地與其他土地（農地/林地/山坡地）分開各列 5 筆**。",
"每筆為**銷售中**標的（含開價總價），對照同路段/同地段、同面積、**同使用分區**（建地對建地成交、農地對農牧/林地成交）的最近 3 筆實價成交。",
"附近重要設施＝直線距離（科學園區/工業區/台積電廠/景點/交通樞紐 17 處，見第四节）。",
"租金參考＝同路段、同建物型態、面積±40% 的最近 3 筆**租賃實價成交**；分租一律標明**大樓套房/公寓套房/透天套房/雅房＋分租坪數**（分租單價不可與整層混比）。",
"5km招租量＝591租屋網**在售**租盤（直線5公里內含跨區），分整層/套房/雅房；「區租賃成交近12月」＝該區租賃實價筆數（需求端）。",
"實價來源：內政部實價登錄 Open Data 2023Q4–2026Q3（高雄市 122,538 筆；租賃 64,556 筆）。金額單位：萬台幣（租金為元/月）。","",
"## 一、銷售中房屋（大樓/透天）× 附近實價成交","",
"| # | 行政區 | 類型 | 路段 | 坪數 | 開價總價 | 開價單價/坪 | 屋齡 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 租金參考(租賃實價) | 5km招租量/租賃熱度 | 連結 |",
"|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for i,t in enumerate(H,1):
    deals=near_h(t)
    ds='；'.join(fmt(r,'H') for r in deals) or f"（{t['dist']}同路段近期無成交）"
    fl='、'.join(t.get('flags') or [])
    age=str(t.get('yr',''))+(f'（{fl}）' if fl else '')
    out.append(f"| H{i} | {t['dist']} | {t.get('type','')} | {t.get('road') or t.get('name','')} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {age} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {rent_cell('H'+str(i))} | {supply_cell('H'+str(i))} | {t['url']} |")
def land_table(rows,pre,title,note):
    blk=["",f"## {title}","",note,"",
    "| # | 行政區 | 土地類型 | 標題 | 坪數 | 開價總價 | 開價單價/坪 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 5km招租量/租賃熱度 | 連結 |",
    "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i,t in enumerate(rows,1):
        deals=near_l(t,pre)
        ds='；'.join(fmt(r,'L') for r in deals) or f"（{t['dist']}同類土地近期無成交）"
        blk.append(f"| {pre}{i} | {t['dist']} | {ltype(t)} | {(t.get('title') or '')[:34]} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {supply_cell(pre+str(i))} | {t['url']} |")
    return blk
out+=land_table(LB,'B','二、銷售中土地 — 建地（5 筆）','建地＝標題含建地/建築地/住宅用地/都市土地/基地，已排除農山坡、持分、共有、道路用地。')
out+=land_table(LO,'O','三、銷售中土地 — 其他土地：農地/林地/山坡地（5 筆）','其他土地＝農地、林地、山坡地等（非建地）。**農地原則不可建築**，需查農牧用地編定、是否有既有農業使用證明；山坡地另查山坡地保育區/土保管制。目前市場「林地」純掛牌極少（全高雄<10 筆），以農地/山坡地為主。')
out+=["","## 四、重要設施座標一覽","","| 設施 | 位置（OSM/公開地址匹配） |","|---|---|"]
for k,v in FAC.items():
    out.append(f"| {k} | {v[2][:50]} |")
out+=["","## 五、警示與備註",
"- 折價%＝開價單價 vs 該行政區**同類型**掛牌中位數（房屋對大樓/透天中位、建地對建地中位、農地對農地中位）；偏離大者先查瑕疵。",
"- **B1 小港 292.7 坪 2.1萬/坪**：單價不到中位 1/4，必查無臨路/袋地、分區（保护区混掛）。**B4 燕巢 173.9 坪**標題自註「非都市土地沒有臨路」＝袋地，出入需協商通行權。",
"- **B2 小港大坪頂「預計整體開發」**：整體開發區出讓前建照受限，僅適合長期布局。",
"- **O 組農地**：購買人需農保/農民身分才能取得農地所有權（小作經濟區內）；「低單價」常反映無灌溉、無臨路、分區管制。O4 燕巢山坡地另查山坡地滑動/土保限制。",
"- 房屋全為大樓/透天（本版已排除公寓）；H1/H3/H8 茄萣、H2/H9 路竹屬沿海/郊區低總價盤，流動性低、轉售期長。",
"- 土地座標多以行政區中心匹配（標題無路段者），設施直線距離與 5km 招租量誤差可達數公里；房屋以路段定位較準。",
"- 租金僅供參考：租賃實價坪數為登記面積，月租總額比每坪單價可靠；分租（套房/雅房）坪數為分租坪數，單價天然偏高。",
"- 5km招租量＝供給端（在售租盤）；區租賃成交近12月＝需求端。**H7 大樹、H10 阿蓮 5km 內無在售租盤**＝當地租屋市場幾乎不存在，收租策略不可行；H4 梓官供給 126 筆但年成交僅 44 筆＝供給過剩。H5 前鎮、H6 前金供給與需求皆強。",
"- 本版（v3）依 Ed 指示：房屋限大樓/透天；土地改建地 5＋其他土地（農/林/山坡）5 分開列。舊版保留。"]
p=f'/home/kevin/HousePurchase/高雄市-獲利標的-實價登錄比較-{DATE}.md'
open(p,'w').write('\n'.join(out))
print('WROTE',p,os.path.getsize(p),'bytes')
