# 任務三・台積電≤5km 單獨一類：房+土混合選 10 標的（Ed 11-01 規格）
import json, os, math

D = os.path.expanduser
S = D('~/.hermes/cache/scratch/tsmc5')
ANCH = {'台南市': {'14廠': (23.11450, 120.27483), '18廠': (23.11607, 120.26145)},
        '高雄市': {'22廠': (22.70975, 120.31354)}}
def hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 2 * 6371 * math.asin(math.sqrt(x))

# 房屋池：實際座標 ≤5km，電梯大樓/華廈/透天厝
items = json.load(open(f'{S}/items_exact.json'))
H = [r for r in items if r['km'] is not None and r['km'] <= 5
     and r['typ'] in ('電梯大樓', '華廈', '透天厝')]

# 土地池：實際座標 ≤5km
land = json.load(open(f'{S}/land.json'))
lc = json.load(open(f'{S}/land_coords.json'))
L = []
seen = set()
for r in land:
    pt = lc.get(r['url'])
    if not pt: continue
    a = ANCH[r['city']]
    ds = {k: hav(pt, v) for k, v in a.items()}
    r['km'] = round(min(ds.values()), 1)
    r['km_at'] = min(ds, key=ds.get)
    if r['km'] > 5: continue
    t = r['title']
    if any(w in t for w in ('建地', '住宅區', '商業區', '乙建', '角地', '建商', '基地', '建目')): r['ltype'] = '建地/丁建'
    elif any(w in t for w in ('農', '田', '埤', '塭', '果')): r['ltype'] = '農地'
    elif '林' in t: r['ltype'] = '林地'
    elif '山坡' in t or '甲' in t and '建' not in t: r['ltype'] = '山坡/其他'
    else: r['ltype'] = '其他'
    key = (r['district'], round(r['price']), round(r['ping'], 1))
    if key in seen: continue
    seen.add(key)
    L.append(r)
print('房屋池', len(H), '土地池', len(L))
from collections import Counter
print('土地池分布:', Counter(f"{r['city']}{r['district']}({r['ltype']})" for r in L).most_common(12))

# 選 10：房 5＋土 5；同市 ≤3、同區 ≤2
def pick(pool, n, sortkey):
    out = []; cc = {}; dc = {}
    for r in sorted(pool, key=sortkey):
        if len(out) >= n: break
        if cc.get(r['city'], 0) >= 3 or dc.get((r['city'], r['district']), 0) >= 2: continue
        out.append(r); cc[r['city']] = cc.get(r['city'], 0) + 1; dc[(r['city'], r['district'])] = dc.get((r['city'], r['district']), 0) + 1
    return out

hp = pick(H, 5, lambda r: (r['ratio'] if r['ratio'] else 9, r['km']))
lp = pick(sorted(L, key=lambda r: (0 if r['ltype'] == '建地/丁建' else 1, r['km'], r['unit'])), 5,
          lambda r: (0 if r['ltype'] == '建地/丁建' else 1, r['km'], r['unit']))

def hrow(i, r):
    rt = f"{r['ratio']:.2f}倍" if r['ratio'] else '—'
    note = f"開價為區實價中位({r['med']:.0f}萬/坪)的{rt}；{r['lay']}"
    return (f"| {i} | 房屋 | {r['city']}{r['district']} | {r['name'][:16]} | {r['typ']} | {r['price']:,.0f} | "
            f"{r['ping']} | {r['unit']:,.1f} | **{r['km']} km・{r['km_at']}** | {note} | [連結]({r['url']}) |")
def lrow(i, r):
    note = f"{r['ltype']}｜「{r['title'][:24]}」"
    return (f"| {i} | 土地 | {r['city']}{r['district']} | （見備註標題） | 土地 | {r['price']:,.0f} | "
            f"{r['ping']:,.1f} | {r['unit']:,.2f} | **{r['km']} km・{r['km_at']}** | {note} | [連結]({r['url']}) |")

sel = hp + lp
rows = [hrow(i, r) if r.get('typ') else lrow(i, r) for i, r in enumerate(sel, 1)]
HDR = ('| # | 類別 | 位置 | 物件 | 類型 | 總價(萬) | 坪數 | 單價(萬/坪) | 距最近台積電廠直線 | 備註 | 連結 |\n'
       '|---|---|---|---|---|---|---|---|---|---|---|')
fab_cnt = Counter(r['km_at'] for r in sel)
md = f"""# 台積電5公里內標的 10 選（台南×高雄，2026-11-01）

## 規格（Ed 11-01 指定）
- ≤5 km 單獨一類，**不限房屋/土地型態**；房屋優先取電梯大樓/華廈/透天（公寓不入）；共 10 個標的（房5＋土5）
- 距離＝**物件實際座標（591 詳情頁地圖釘）→ 最近台積電廠房（OSM 實位）直線距離**，欄位已標明廠別；同市最多3件、同區最多2件，避免全部堆同一區
- 廠房座標：14廠＝善化南科北路｜18廠＝安定北園三路｜22廠＝楠梓園區北路P1–P3。廠別分布：{'、'.join(f'{k}{v}件' for k, v in fab_cnt.items())}
- 資料源：591 房屋掃描（10-30/10-28 檔，521 件中 479 件有座標）＋土地掃描（10-30 檔，候選區 218 件抓座標）；土地備註欄含 591 標題原文（含使用分區線索）
- 提醒：591 地圖釘為反地址洩漏可偏移 50–300m；開價為掛價，成交再讓 3–8%；農地購買有自用耕作、农业使用等法規限制，投前查使用分區

{HDR}
{chr(10).join(rows)}

## 備選（池內其他低價件，各取前5）
房屋：{'；'.join(f"{r['city']}{r['district']}{r['name'][:10]}({r['price']:,.0f}萬,{r['km']}km·{r['km_at']})" for r in sorted(H, key=lambda x: (x['ratio'] or 9))[5:10])}
土地：{'；'.join(f"{r['city']}{r['district']}{r['title'][:12]}({r['price']:,.0f}萬,{r['km']}km·{r['km_at']})" for r in sorted(L, key=lambda x: (0 if x['ltype']=='建地/丁建' else 1, x['km'], x['unit']))[5:10])}
"""
out = D('~/HousePurchase/台積電5公里-台南高雄-標的10-2026-11-01.md')
open(out, 'w').write(md)
print('WROTE', out, len(md))
for r in sel:
    print(('房' if r.get('typ') else '土'), r['city'], r['district'], r['km'], r['km_at'], r['price'])
