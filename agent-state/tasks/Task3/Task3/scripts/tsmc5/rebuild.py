# 用 591 詳情頁實際座標重建報告（Ed 10-31 標準：距離=物件座標→廠區座標）
import json, os, subprocess, math, time

D = os.path.expanduser
S = D('~/.hermes/cache/scratch/tsmc5')
data = json.load(open(f'{S}/result.json'))
items = data['items']
med = {tuple(k.split('|')): v for k, v in data['med'].items()}
coords = json.load(open(f'{S}/coords.json'))
geo = json.load(open(D('~/.hermes/cache/scratch/tsmc15/geo.json')))

def geoq(q):
    if q in geo and geo[q]: return tuple(geo[q])
    url = 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + subprocess.run(
        ['python3', '-c', f'import urllib.parse,sys;print(urllib.parse.quote({q!r}))'],
        capture_output=True, text=True).stdout.strip()
    out = subprocess.run(['curl', '-sS', '-A', 'hermes-listing-analysis/1.0', url],
                         capture_output=True, text=True, timeout=30).stdout
    try:
        j = json.loads(out)
        geo[q] = (float(j[0]['lat']), float(j[0]['lon'])) if j else None
    except Exception:
        geo[q] = None
    time.sleep(1.2)
    return geo[q]

def hav(a, b):
    la1, lo1 = a; la2, lo2 = b
    p = math.pi / 180
    x = math.sin((la2-la1)*p/2)**2 + math.cos(la1*p)*math.cos(la2*p)*math.sin((lo2-lo1)*p/2)**2
    return 2 * 6371 * math.asin(math.sqrt(x))

# 廠區錨點＝OSM 實際廠房 POI（10-31 查證）
ANCH = {
    '14廠': (23.11450, 120.27483),   # 台積電(十四A), 善化區南科北路
    '18廠': (23.11607, 120.26145),   # 台積電南科18廠, 安定區北園三路
    '22廠': (22.70975, 120.31354),   # TSMC Fab22 P1–P3 _centroid, 楠梓區園區北路
}

TN = [k for k in ('14廠', '18廠')]
nofb = 0
for r in items:
    pt = coords.get(r['url'])
    r['exact'] = pt is not None
    if not r['exact']: nofb += 1
    keys = TN if r['city'] == '台南市' else ['22廠']
    if pt:
        ds = {k: round(hav(pt, ANCH[k]), 1) for k in keys}
        r['km'] = min(ds.values()); r['km_at'] = min(ds, key=ds.get)
    else:
        r['km'] = None; r['km_at'] = '?'
    m = med.get((r['city'], r['district']))
    r['med'] = m
    r['ratio'] = round(r['unit'] / m, 2) if m else None
    r['gap'] = round((m - r['unit']) * r['ping'], 0) if m else None
print('no-coord fallback:', nofb, '/', len(items))

A = sorted([r for r in items if r['km'] is not None and r['km'] <= 5], key=lambda r: r['unit'])
B = sorted([r for r in items if r['price'] < 1500 and r['ratio'] is not None and r['ratio'] <= 0.85
            and r['typ'] in ('電梯大樓', '華廈', '透天厝')], key=lambda r: r['ratio'])
print('A(實際座標≤5km):', len(A), ' B:', len(B))
json.dump(items, open(f'{S}/items_exact.json', 'w'), ensure_ascii=False)

def row(r, i):
    rt = f"{r['ratio']:.2f}" if r['ratio'] is not None else '—'
    md = f"{r['med']:.1f}" if r['med'] else '—'
    gp = f"{r['gap']:+,.0f}" if r['gap'] is not None else '—'
    yr = r['yr'] if r['yr'] not in ('-', '') else '—'
    km_at = f"{r['km']}km·{r['km_at']}" if r['km'] is not None else '查無座標'
    return (f"| {i} | {r['district']} | {r['name'][:16]} | {r['typ']} | {r['lay']} | {yr} | {r['fl']} | "
            f"{r['price']:,.0f} | {r['ping']} | {r['unit']:,.1f} | {md} | {rt} | {gp} | {km_at} | [連結]({r['url']}) |")

HDR = ('| # | 行政區 | 物件 | 類型 | 格局 | 屋齡 | 樓層 | 總價(萬) | 權狀坪 | 開價單價(萬/坪) | 區實價中位 | 開價/實價 | 差額(萬) | 最近廠區(實際座標直線) | 連結 |\n'
       '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')

def table(rows):
    return '\n'.join([HDR] + [row(r, i) for i, r in enumerate(rows, 1)])

nA_tn = sum(1 for r in A if r['city'] == '台南市')
dist_tally = {}
for r in A: dist_tally[(r['city'], r['district'], r['km_at'])] = dist_tally.get((r['city'], r['district'], r['km_at']), 0) + 1
tally_txt = '、'.join(f'{c}{d}→{a}{n}件' for (c, d, a), n in sorted(dist_tally.items(), key=lambda x: -x[1]))

md_txt = f"""# 正常銷售房屋・台南×高雄 × 台積電周邊與低總價獲利空間（2026-10-31，實際座標版）

## 方法（Ed 10-31 標準：距離一律用物件實際座標計算）
- 距離＝**591 詳情頁內嵌地圖座標**（物件定位釘，仲介可故意偏移約 50～300m）→ 廠區實際廠址座標，直線距離；抓不到座標的 {nofb} 件不進 A 組
- 廠區錨點＝**OSM 實際廠房座標**（10-31 查證）：台南＝**14廠**（善化區南科北路，14A）、**18廠**（安定區北園三路，3nm/5nm 超大廠）；高雄＝**22廠**（楠梓園區北路 P1–P3，2nm 已量產；實測廠房位置比園區几何中心偏南西約2km，本表已用廠房真位）。「最近廠區」欄標明離哪座廠最近
- 注意：善化・安定本來就有台積電廠（14廠登記地址在善化區南科北路；18廠跨安定・善化；AP2 也在園區）——善化/安定物件距離近是合理的
- A＝距任一廠 ≤5 km（{len(A)} 件）；B＝總價<1500萬 且 開價 ≤ 區實價中位×0.85（{len(B)} 件；「單價低於1500萬」依總價解讀）
- 區實價中位：實價登錄住宅成交（台南 2025 起全量；高雄 114S1–115S3 季檔，扣車位價換算萬/坪）
- 差額(萬)＝(區實價中位−開價單價)×權狀坪，未扣屋況/車位/稅費
- 資料源：591 待售掃描（台南 10-30、高雄 10-28 檔）

## A. 台積電5公里內待售房屋（{len(A)} 件，依開價單價排序）
分布：{tally_txt}

{table(A)}

## B. 低總價獲利空間：總價<1500萬 且 開價≤區實價×0.85（{len(B)} 件，依折價排序；距離欄同為實際座標）
{table(B)}

## 提醒
- 591 開價是掛價，成交再讓 3～8%；「開價≤區實價中位」＝議價起點已佔優
- 區實價中位混全部建物型（含公寓），電梯產品可比基準通常更高，比率對大樓/華廈較寬容
- 591 地圖釘為反地址洩漏設計可能有偏移；投前仍以實地/詳情頁「地段」欄人工確認
- 楠梓22廠第二階段2027年7月納編＋P6；南科 A 區 2nm 廠 2026 動工（安定）、三期 CoWoS 廠——善化・安定・新市・楠梓周邊租購需求持續
"""
out = D('~/HousePurchase/正常銷售房屋-台南高雄-台積電5公里與低總價獲利-2026-10-31.md')
open(out, 'w').write(md_txt)
print('WROTE', out, len(md_txt))
for r in A[:20]:
    print(f"{r['city']}{r['district']} {r['name'][:14]} {r['typ']} {r['price']:,.0f}萬/{r['ping']}坪 單價{r['unit']} vs {r['med']}={r['ratio']} | {r['km']}km·{r['km_at']} | {r['url']}")
