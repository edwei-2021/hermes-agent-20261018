#!/usr/bin/env python3
import pickle, re, statistics, datetime
bld,lnd=pickle.load(open('/home/kevin/.hermes/cache/scratch/lvr_ks.pkl','rb'))
DATE="2026-10-28"
def D(s):
    try: return datetime.date.fromisoformat(s)
    except Exception: return None
for r in bld+lnd: r['_d']=D(r.get('_date') or '')
H=[('茄萣區','光復街','透天厝',68.73,34,398,5.79),('茄萣區','光明街','透天厝',68.08,31,688,10.11),
   ('路竹區','華光路','透天厝',63.14,31,798,12.64),('梓官區','信義路','透天厝',59.02,44,600,10.17),
   ('茄萣區','建中街','電梯大樓',29.97,30,398,13.28),('路竹區','潭墘路','透天厝',50.42,33,880,17.45),
   ('左營區','後昌路','公寓',31.58,41,458,14.5),('大樹區','統嶺路','透天厝',50.14,33,498,9.93),
   ('左營區','左營大路','公寓',33.06,38,498,15.06),('苓雅區','武慶三路','公寓',31.01,43,368,11.87)]
Ld=[('左營區',['蓮池潭','舊城','左營'],12.4,115,9.27),('小港區',[],292.7,618,2.11),
    ('仁武區',['八卦'],21.0,150,6.99),('左營區',['蓮池潭','左營'],31.0,598,19.29),
    ('林園區',['中汕'],321.3,798,2.48),('鳳山區',['黃埔'],43.0,598,13.92),
    ('楠梓區',[],39.9,688,17.23),('橋頭區',['甲圍','橋頭'],52.9,480,9.07),
    ('鼓山區',[],26.3,938,35.64),('左營區',['左營'],30.6,998,32.67)]
def tmatch(typ, form):
    if typ=='透天厝': return form=='透天厝'
    if typ=='公寓': return form.startswith('公寓')
    return form.startswith(('住宅大樓','華廈'))
def match_bld(dist,road,typ,ping,yr):
    built=2026-yr
    def ok(r,road_req):
        if r['_dist']!=dist or not r['_unit'] or not tmatch(typ, r['建物型態']): return False
        if road_req and r['_road']!=road: return False
        if not r['_ping'] or abs(r['_ping']-ping)/ping>0.4: return False
        if r['_yr'] and abs(r['_yr']-built)>15: return False
        return True
    t1=[r for r in bld if ok(r,True)]
    s1={id(r) for r in t1}
    t2=[r for r in bld if id(r) not in s1 and ok(r,False)]
    pool=(t1+t2)
    pool.sort(key=lambda r: r['_d'] or datetime.date(2000,1,1), reverse=True)
    return pool[:10], t1
def match_land(dist,kws,ping):
    def ok(r,kw_req):
        if r['_dist']!=dist or not r['_unit'] or not r['_ping']: return False
        if abs(r['_ping']-ping)/max(ping,1)>0.6: return False
        if not (r.get('都市土地使用分區') or '').strip(): return False
        if kw_req and kws and not any(k in (r.get('土地位置建物門牌') or '') for k in kws): return False
        return True
    t1=[r for r in lnd if ok(r,True)] if kws else []
    s1={id(r) for r in t1}
    t2=[r for r in lnd if id(r) not in s1 and ok(r,False)]
    pool=(t1+t2)
    pool.sort(key=lambda r: r['_d'] or datetime.date(2000,1,1), reverse=True)
    return pool[:10], len(t1)
def med(v): return statistics.median(v) if v else None
def anon(addr):
    a=re.sub(r'\d+號','**號',addr or ''); a=re.sub(r'\d+巷','**巷',a)
    return a
def stats_line(recs, ask, unitk='_unit'):
    units=[r[unitk] for r in recs if r.get(unitk)]
    if not units: return "無可比登錄"
    m=med(units); mn=min(units); mx=max(units)
    recent=[r[unitk] for r in recs if r['_d'] and r['_d']>=datetime.date(2025,10,28)]
    trend=f"近1年中位 {med(recent):.1f}（{len(recent)}筆）" if recent else "近1年無成交"
    diff=(ask-m)/m*100
    verdict=f"掛牌 {ask} vs 實價中位 {m:.1f} → {'低於實價（折價空間）' if diff<0 else '高於實價（溢價）'} {abs(diff):.0f}%"
    return f"實價中位 {m:.1f}（區間 {mn:.1f}~{mx:.1f}，n={len(units)}）｜{trend}｜{verdict}"
out=[]
out.append(f"# 高雄市 獲利標的 × 實價登錄比較 — {DATE}\n")
out.append("實價資料來源：內政部不動產交易實價查詢服務網 Open Data（plvr.land.moi.gov.tw），112S4–115S3 季全量檔（2023-10～2026-09），高雄市房地 99,921 筆、土地 22,617 筆")
out.append("房屋實價＝(總價−車位價)÷(建物移轉面積−車位面積) 換算萬/坪；土地實價＝總價÷面積")
out.append("比對條件：同行政區，路段/地段優先 → 同建物型態、面積±40%（土地±60%）、屋齡±15年，按交易日取最近 10 筆；「近1年」＝2025-10-28 以後\n")
out.append("## 重點發現（以「同路段實價」為準，區域中位僅供參考）\n")
out.append("1. **H1 茄萣光復街透天（398萬）：警告** — 同街 72/74 號 2026-05 以 4.29 萬/坪成交、規格與本標的完全相同（68.7坪／1992年完工），極可能同一物件 5 個月前轉手；現掛比該筆成交價高 35%。區域中位 11.2 萬/坪是錯覺，本街實際成交帶 3.8~4.3 萬/坪。")
out.append("2. **房屋真正有折價的只有 3 筆**：H4 梓官信義路（掛牌 10.17 vs 同路段實價中位 17.8，-43%，n=4）、H7 左營後昌路（-12%，n=14）、H10 苓雅武慶三路（-8%，n=12）。")
out.append("3. **掛牌已溢價、無獲利空間**：H5 茄萣建中街 +21%、H9 左營左營大路 +16%（區域中位看似便宜但同路段 21 筆成交中位僅 13.0）、H3 路竹華光路 +10%（同路段 10 筆中位 11.4）、H6 潭墘路 +4%。")
out.append("4. **H8 大樹統嶺路**：區域中位看似 -35%，但同路段唯一一筆成交（統嶺路 50 坪級）僅 5.4 萬/坪，掛牌 9.93 比它高 85%；n=1 證據弱，但建議先查該路段實價再出價。")
out.append("5. **土地折價幅度大但要小心**：比對表全部限定「有都市使用分區」的成交，單價仍受分區（商業/住宅/工業）、臨路條件影響極大；標的多為農業地或巷內土地，L1/L3/L6 顯示的 -60%~-82% 差距多為性質差而非純折價。較可信的是 L7 楠梓（-41%）、L2 小港（-58%）。L9 鼓山、L10 左營掛牌已溢價。")
out.append("6. 土地每筆實價請以「都市土地使用分區」欄核對性質後再下判斷（表內已附）。")
out.append("")
out.append("## 房屋（10 標的）\n")
for i,(dist,road,typ,ping,yr,price,ask) in enumerate(H,1):
    recs,t1=match_bld(dist,road,typ,ping,yr)
    n1=len(t1)
    out.append(f"### H{i} {dist}{road} {typ} {price}萬／{ping}坪／掛牌 {ask} 萬/坪（屋齡{yr}年）")
    out.append(f"相近實價登錄 {len(recs)} 筆（同路段 {n1} 筆）\n")
    if recs:
        out.append("| # | 交易日期 | 位置 | 型態 | 坪數 | 完成年 | 實價(萬/坪) |")
        out.append("|---|---|---|---|---|---|---|")
        for j,r in enumerate(recs,1):
            star=' ★同路段' if r in t1 else ''
            out.append(f"| {j} | {r.get('_date','')} | {anon(r.get('土地位置建物門牌',''))[:26]}{star} | {r['建物型態'][:6]} | {r['_ping']} | {r.get('_yr') or ''} | {r['_unit']} |")
        line=stats_line(recs,ask)
        if t1:
            ru=[r['_unit'] for r in t1 if r['_unit']]
            line+=f"\n\n**同路段（{road}）實價中位 {med(ru):.1f} 萬/坪（n={len(ru)}）→ 掛牌 {'低於' if ask<med(ru) else '高於'}同路段實價 {abs((ask-med(ru))/med(ru)*100):.0f}%**"
        if i==1:
            line+="\n\n⚠ 光復街72/74號 2026-05-29 以 4.29 萬/坪（約295萬）成交，規格（68.7坪／1992年完工）與本標的完全一致，極可能為同一物件轉手：現掛 398萬＝比 5 個月前成交價溢價 35%。同街 69 號 2025-01 亦僅 3.8 萬/坪。本標的真實行情錨點是 4~4.3 萬/坪，非區域中位 11.2。"
        out.append("\n"+line)
    out.append("")
out.append("## 土地（10 標的）\n")
for i,(dist,kws,ping,price,ask) in enumerate(Ld,1):
    recs,n1=match_land(dist,kws,ping)
    kw='/'.join(kws) if kws else '全區'
    out.append(f"### L{i} {dist}（{kw}） {ping}坪／{price}萬／掛牌 {ask} 萬/坪")
    out.append(f"相近實價登錄 {len(recs)} 筆（含地段關鍵字 {n1} 筆）\n")
    if recs:
        out.append("| # | 交易日期 | 位置 | 使用分區 | 坪數 | 實價(萬/坪) |")
        out.append("|---|---|---|---|---|---|")
        for j,r in enumerate(recs,1):
            out.append(f"| {j} | {r.get('_date','')} | {anon(r.get('土地位置建物門牌',''))[:24]} | {(r.get('都市土地使用分區') or '').strip()[:8]} | {r['_ping']} | {r['_unit']} |")
        out.append("\n"+stats_line(recs,ask))
    out.append("")
p=f"/home/kevin/HousePurchase/高雄市-獲利標的-實價登錄比較-{DATE}.md"
open(p,'w').write("\n".join(out)+"\n")
print("written:", p)
