#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# v4 報告（高雄）：台積電5km特別類（房屋限大樓/透天5＋土地任意型5）＋一般類（房屋不限型10＋建地5＋其他土地5）
import pickle, re, math, json, os
DATE='2026-10-29'
S='/home/kevin/.hermes/cache/scratch/'
G=json.load(open(S+'ks_geo_v4.json'))
FAC=G['fac']; TSMC=tuple(G['tsmc'])
TH,H,TL,LB,LO=G['TH'],G['H'],G['TL'],G['LB'],G['LO']
RR=json.load(open(S+'rent_refs_v4.json'))
Hh,Ll=pickle.load(open(S+'lvr_ks.pkl','rb'))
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
    cands.sort(key=lambda r:r['_date'] or '',reverse=True)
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
    cands.sort(key=lambda r:r['_date'] or '',reverse=True)
    return cands[:3]
def fmt(r,kind):
    a=re.sub(r'^高雄市[^區]{1,4}區','',r.get('土地位置建物門牌','')).translate(str.maketrans('０１２３４５６７８９','0123456789'))
    tot=int(r['總價元'])/10000
    return f"{a} {r['_ping']}坪 {tot:.0f}萬（{r['_unit']}萬/坪，{r['_date'][:7]}"+(f"，屋齡{2026-r['_yr']}年" if kind=='H' and r.get('_yr') else '')+"）"
def house_table(rows,pre,title,note):
    blk=["",f"## {title}","",note,"",
    "| # | 行政區 | 類型 | 路段 | 坪數 | 開價總價 | 開價單價/坪 | 屋齡 | 距台積電F22 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 租金參考(租賃實價) | 5km招租量/租賃熱度 | 連結 |",
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i,t in enumerate(rows,1):
        deals=near_h(t)
        ds='；'.join(fmt(r,'H') for r in deals) or f"（{t['dist']}同路段近期無成交）"
        fl='、'.join(t.get('flags') or [])
        age=str(t.get('yr',''))+(f'（{fl}）' if fl else '')
        km=t.get('tsmc_km')
        blk.append(f"| {pre}{i} | {t['dist']} | {t.get('type','')} | {t.get('road') or t.get('name','')} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {age} | {f'{km}km' if km is not None else '—'} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {rent_cell(pre+str(i))} | {supply_cell(pre+str(i))} | {t['url']} |")
    return blk
def land_table(rows,pre,title,note,cls='B'):
    blk=["",f"## {title}","",note,"",
    "| # | 行政區 | 土地類型 | 標題 | 坪數 | 開價總價 | 開價單價/坪 | 距台積電F22 | 附近重要設施(直線) | 附近實價成交(總價/單價) | 5km招租量/租賃熱度 | 連結 |",
    "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i,t in enumerate(rows,1):
        c=t.get('cls',cls)
        deals=near_l(t,c)
        ds='；'.join(fmt(r,'L') for r in deals) or f"（{t['dist']}同類土地近期無成交）"
        km=t.get('tsmc_km')
        blk.append(f"| {pre}{i} | {t['dist']} | {ltype(t)} | {(t.get('title') or '')[:34]} | {t['ping']} | **{t['price']}萬** | {t['unit']} | {f'{km}km' if km is not None else '—'} | {facs((t['geo'][0],t['geo'][1]))} | {ds} | {supply_cell(pre+str(i))} | {t['url']} |")
    return blk
out=[f"# 高雄市 銷售中標的 × 實價登錄比較（修訂 v4：台積電5km特別類） {DATE}","",
"規則（本版更新）：",
"1. **台積電5km特別類**＝距台積電高雄廠（F22，楠梓園區北路）直線≤5公里：房屋**限電梯大樓/華廈/透天厝** 5 筆＋土地**不限類型**（建地/農地/山坡地皆可）5 筆。",
"2. **一般類**＝其餘標的，**房屋不限型態（含公寓）**，只看獲利機會（vs 行政區中位折價）與出租難度（5km招租量＋區租賃成交）：房屋 10 筆＋建地 5 筆＋其他土地（農/林/山坡）5 筆。",
"3. 價格上限：房屋≤2000萬、土地≤1500萬；屋齡<50（≥40 標註）。實價對照＝同路段/同地段、同面積、**同使用分區**的最近 3 筆成交。",
"4. 租金參考＝同路段同類建物租賃實價成交；分租標明**大樓套房/公寓套房/透天套房/雅房＋分租坪數**。5km招租量＝591租屋網在售租盤；「區租賃成交近12月」＝需求端。",
"5. 台積電距離：房屋以路段定位（準）；土地以行政區中心近似（誤差可達數公里）。",
"實價來源：內政部實價登錄 Open Data 2023Q4–2026Q3（高雄市 122,538 筆；租賃 64,556 筆）。金額單位：萬台幣（租金為元/月）。",""]
out+=house_table(TH,'TH','一、台積電5km類 — 房屋（限大樓/華廈/透天，5 筆）','F22 廠區（2奈米 Mega-Fab，P1 已量產、P2 2026Q4 營運、P3-P5 2027 投產）周邊直線 5km 內、開價 vs 區中位折價最大的大樓/透天。')
out+=land_table(TL,'TL','二、台積電5km類 — 土地（不限類型，5 筆）','土地不限類型（本版依 Ed 指示放寬）；實價對照仍採同分區（建地對都市土地成交、農地對農牧用地成交）。')
out+=house_table(H,'H','三、一般類 — 房屋（不限型態，含公寓，10 筆）','排除台積電5km類已選標的；依「開價 vs 行政區中位折價」排序，每區≤3 筆。公寓標的出租報酬通常較高但轉售性較差。')
out+=land_table(LB,'B','四、一般類 — 建地（5 筆）','建地＝標題含建地/建築地/住宅用地/都市土地/基地，已排除農山坡、持分、共有、道路用地。')
out+=land_table(LO,'O','五、一般類 — 其他土地：農地/林地/山坡地（5 筆）','其他土地＝農地、林地、山坡地等（非建地）。農地原則不可建築；山坡地另查山坡地保育區/土保管制。全市「林地」純掛牌極少（<10 筆），以農地/山坡地為主。')
out+=["","## 六、重要設施座標一覽","","| 設施 | 位置（OSM/公開地址匹配） |","|---|---|"]
for k,v in FAC.items():
    out.append(f"| {k} | {v[2][:50]} |")
out+=["","## 七、警示與備註",
"- 折價%＝開價單價 vs 該行政區同類型掛牌中位數；偏離大者先查瑕疵。",
"- **台積電類房屋 TH4/TH5（楠梓芎蕉五街 9.7 坪套房 198/238萬）**：單間套房型，同路段分租實價 5,200-5,500元/月、楠梓區近12月租賃成交 2,497 筆（全市最高）＝F22 供應鏈租盤需求強；但需查套房分租合法登記（內政部住宅租賃契約限定「整層/獨立套房」合法，多間分租需租屋場登記）。",
"- **TH1-TH3（左營重清/文慈/文育）**：距 F22 2-4.6km，5km 內在售租盤 1,284-1,406 筆、區年租賃成交 1,939 筆＝供給需求兩旺，好出租但競爭也多。",
"- **台積電類土地 TL**：大社/仁武農地（鐵皮屋農舍、渡假山莊型）價格低但**農地購買需農民身分**、鐵皮建物多屬違建；TL4 橋頭甲圍建地 52.9 坪 9.07萬/坪鄰近高大特區，是 5 筆中唯一可直接建築者。土地距離為行政區中心近似。",
"- **一般類 H5/H10（左營公寓）**距 F22 僅 1.2-2.7km，但因型態限制不入台積電類；公寓總價低、租金報酬高，自用出租可評估，增值彈性不如大樓。",
"- **B1 小港 292.7 坪 2.1萬/坪**：單價不到中位 1/4，必查無臨路/袋地、分區混掛。**B4 燕巢**標題自註「非都市土地沒有臨路」＝袋地。",
"- **O 組農地**：需農保/農民身分；低單價常反映無灌溉、無臨路、分區管制。",
"- 土地座標多以行政區中心匹配，設施直線距離與 5km 招租量誤差可達數公里；房屋以路段定位較準。",
"- 租金僅供參考：租賃實價坪數為登記面積，月租總額比每坪單價可靠；分租坪數為分租坪數，單價天然偏高。",
"- **H1/H3/H7 茄萣 5km 內僅 8 筆租盤、區年成交 18 筆**＝租屋市場幾乎不存在，收租不可行；**H4 梓官供給 126 筆/年成交 44 筆**＝供給過剩。",
"- 本版（v4）依 Ed 指示：房屋開放全部型態；新增台積電5km特別類（房屋限大樓/透天5＋土地不限型5）。嘉義市、台南市另檔。"]
p=f'/home/kevin/HousePurchase/高雄市-獲利標的-實價登錄比較-{DATE}.md'
open(p,'w').write('\n'.join(out))
print('WROTE',p,os.path.getsize(p),'bytes')
