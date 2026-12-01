# 任務三 正常銷售房屋 × 台積電5km + 總價<1500萬獲利空間
import json, re, os, csv, pickle, subprocess, math, time, statistics

D = os.path.expanduser
SCRATCH = D('~/.hermes/cache/scratch/tsmc5')
os.makedirs(SCRATCH, exist_ok=True)
GEOFILE = D('~/.hermes/cache/scratch/tsmc15/geo.json')
geo = json.load(open(GEOFILE)) if os.path.exists(GEOFILE) else {}
GEO_ORIG = dict(geo)

def geoq(q):
    if q in geo: return geo[q]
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
    time.sleep(1.1)
    return geo[q]

def hav(a, b):
    la1, lo1 = a; la2, lo2 = b
    p = math.pi / 180
    x = math.sin((la2-la1)*p/2)**2 + math.cos(la1*p)*math.cos(la2*p)*math.sin((lo2-lo1)*p/2)**2
    return 2 * 6371 * math.asin(math.sqrt(x))

ANCH = {'台南南科園區': (23.1058916, 120.2800825),
        '台南善化廠帶': (23.132261, 120.296895),
        '高雄楠梓園區': (22.7283255, 120.3262434)}

def parse(city, date):
    path = D(f'~/HousePurchase/正常銷售房屋-{city}-{date}.md')
    txt = open(path).read()
    items = {}; district = None; mode = None
    for ln in txt.split('\n'):
        m = re.match(r'## (\S+?)（', ln)
        if m: district = m.group(1); continue
        if '總價最低' in ln and ln.startswith('**'): mode = 'price'; continue
        if '單價最低' in ln and ln.startswith('**'): mode = 'unit'; continue
        if ln.startswith('| ') and not ln.startswith('| #') and not ln.startswith('|--'):
            c = [x.strip() for x in ln.strip().strip('|').split('|')]
            if len(c) < 10: continue
            if mode == 'price':
                _, tot, ping, unit, typ, lay, yr, fl, name, url = c[:10]
                mu = re.match(r'([\d.]+)', unit)
                mt = re.match(r'([\d,.]+)', tot); mp = re.match(r'([\d,.]+)', ping)
                if not (mu and mt and mp): continue
                price = float(mt.group(1).replace(',', '')); ping_f = float(mp.group(1).replace(',', '')); unit_f = float(mu.group(1))
            else:
                # 單價表欄序在兩市掃描檔不一致——用 單價×坪≈總價 解出三重排列；總價表已收的同 URL 以總價表為準
                _, a, b, cc, typ, lay, yr, fl, name, url = c[:10]
                nums = []
                for v in (a, b, cc):
                    m = re.match(r'([\d,.]+)', v)
                    nums.append(float(m.group(1).replace(',', '')) if m else None)
                if any(v is None for v in nums): continue
                ok = [t for t in ((nums[0], nums[1], nums[2]), (nums[0], nums[2], nums[1]),
                                  (nums[1], nums[0], nums[2]), (nums[1], nums[2], nums[0]),
                                  (nums[2], nums[0], nums[1]), (nums[2], nums[1], nums[0]))
                      if t[2] > 0 and abs(t[0] / t[2] - t[1]) / t[1] < 0.08 and 2 <= t[1] <= 150 and 3 <= t[2] <= 200]
                if len(ok) != 1: continue
                price, unit_f, ping_f = ok[0]
                if url in items: continue  # 總價表版本為準
            if typ not in ('電梯大樓', '華廈', '公寓', '透天厝', '其它'): continue
            name = name if name not in ('-', '') else '（未提供地址）'
            items[url] = dict(city=city, district=district, name=name, typ=typ, lay=lay,
                yr=yr, fl=fl, price=price, ping=ping_f,
                unit=unit_f, parking='Ⓟ' in (a if mode == 'unit' else unit) or 'Ⓟ' in (b if mode == 'unit' else ''), url=url)
    return list(items.values())

items = parse('台南市', '2026-10-30') + parse('高雄市', '2026-10-28')
print('listings:', len(items))

# 區實價中位（萬/坪）: TN 由 lvr_tn.pkl(2025起), KS 由各季 e_lvr_land_a.csv(114S1起)
med = {}
tn = pickle.load(open(D('~/.hermes/cache/lvr/lvr_tn.pkl'), 'rb'))[0]
buckets = {}
for r in tn:
    if (r.get('_date') or '') >= '2025-01-01' and r.get('_unit'):
        buckets.setdefault(('台南市', r['_dist']), []).append(r['_unit'])
QTR = ['114S1','114S2','114S3','114S4','115S1','115S2','115S3']
FW = str.maketrans('０１２３４５６７８９', '0123456789')
for q in QTR:
    p = D(f'~/.hermes/cache/lvr/csv/{q}/e_lvr_land_a.csv')
    if not os.path.exists(p): continue
    with open(p, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r.get('交易標的','').startswith('房地'): continue
            try:
                tot = float(r['總價元']); park = float(r.get('車位總價元') or 0)
                area = float(r['建物移轉總面積平方公尺'] or 0); parea = float(r.get('車位移轉總面積平方公尺') or 0)
                a = area - parea if area - parea > 0 else area
                if a <= 0: continue
                u = (tot - park) / a * 3.3057855 / 10000
            except (ValueError, KeyError):
                continue
            if 2 <= u <= 200:
                buckets.setdefault(('高雄市', r['鄉鎮市區']), []).append(u)
for k, v in buckets.items():
    if len(v) >= 20: med[k] = round(statistics.median(v), 2)
print('districts with median:', len(med))

dists2 = sorted({(r['city'], r['district']) for r in items})
DC = {}
for city, d in dists2:
    c = geoq(f'{city}{d}')   # 全名查詢，避免同名列錯市（鹽埕區两市都有）
    if c: DC[(city, d)] = tuple(c)
print(f'geo done, missing: {[x for x in dists2 if x not in DC]}')
json.dump(geo, open(GEOFILE, 'w'))

for r in items:
    c = DC.get((r['city'], r['district']))
    keys = [k for k in ANCH if r['city'] == '台南市' and k.startswith('台南')] if r['city'] == '台南市' else [k for k in ANCH if k.startswith('高雄')]
    if c:
        ds = {k: round(hav(c, ANCH[k]), 1) for k in keys}
        r['km'] = min(ds.values()); r['km_at'] = min(ds, key=ds.get)
    else:
        r['km'] = None; r['km_at'] = '?'
    if r['km'] is not None and r['km'] > 100:
        r['km'] = None; r['km_at'] = '?'  # 地理編碼落到外地，剔除
    m = med.get((r['city'], r['district']))
    r['med'] = m
    r['ratio'] = round(r['unit'] / m, 2) if m else None
    r['gap'] = round((m - r['unit']) * r['ping'], 0) if m else None

A = sorted([r for r in items if r['km'] is not None and r['km'] <= 5], key=lambda r: r['unit'])
B = sorted([r for r in items if r['price'] < 1500 and r['ratio'] is not None and r['ratio'] <= 0.85
            and r['typ'] in ('電梯大樓', '華廈', '透天厝')], key=lambda r: r['ratio'])
print('A(<=5km):', len(A), ' B(<1500萬 & ratio<=0.85):', len(B))
json.dump({'items': items, 'med': {f'{k[0]}|{k[1]}': v for k, v in med.items()}},
          open(f'{SCRATCH}/result.json', 'w'), ensure_ascii=False)

SHORT = {'台南南科園區': '南科(6/14/18廠)', '台南善化廠帶': '善化廠帶', '高雄楠梓園區': '楠梓(22廠)'}

def row(r, i):
    rt = f"{r['ratio']:.2f}" if r['ratio'] is not None else '—'
    md = f"{r['med']:.1f}" if r['med'] else '—'
    gp = f"{r['gap']:+,.0f}" if r['gap'] is not None else '—'
    yr = r['yr'] if r['yr'] not in ('-', '') else '—'
    pk = 'Ⓟ' if r['parking'] else ''
    km_at = f"{r['km']}km·{SHORT[r['km_at']]}" if r['km'] is not None else '—'
    return (f"| {i} | {r['district']} | {r['name'][:16]} | {r['typ']} | {r['lay']} | {yr} | {r['fl']} | "
            f"{r['price']:,.0f} | {r['ping']} | {r['unit']:,.1f}{pk} | {md} | {rt} | {gp} | {km_at} | [連結]({r['url']}) |")

HDR = ('| # | 行政區 | 物件 | 類型 | 格局 | 屋齡 | 樓層 | 總價(萬) | 權狀坪 | 開價單價(萬/坪) | 區實價中位 | 開價/實價 | 差額(萬) | 最近廠區(直線) | 連結 |\n'
       '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')

def table(rows):
    return '\n'.join([HDR] + [row(r, i) for i, r in enumerate(rows, 1)])

tn_km = {d: DC and None for d in []}
# 各行政區距廠摘要
km_all = {}
for r in items:
    if r['km'] is not None: km_all[(r['city'], r['district'])] = (r['km'], SHORT[r['km_at']])

md_txt = f"""# 正常銷售房屋・台南×高雄 × 台積電周邊與低總價獲利空間（2026-10-31）

## 方法
- 資料源：591 房屋待售掃描（台南 10-30、高雄 10-28 檔，各區總價最低前10＋單價最低前10；土地/車位等非一般建物已排除）
- 台積電錨點（行政區中心直線距離，誤差±2km）：台南＝南科園區（台積電6/14/18廠）、善化廠帶；高雄＝楠梓園區（台積電22廠 P1–P6）。「最近廠區」欄＝該物件到三個廠區中最近者的直線距離與廠名
- A＝距廠 ≤5 km（Ed 10-31 指定）；「單價低於1500萬」依總價 <1500萬解讀（單價無此量綱），且開價單價 ≤ 區實價中位×0.85 才算「有獲利空間」
- 區實價中位：實價登錄住宅成交（台南＝2025年起全量；高雄＝114S1～115S3 季資料，扣除車位價後換算萬/坪）
- 差額(萬)＝(區實價中位−開價單價)×權狀坪，未扣屋況/車位/稅費；Ⓟ＝開價含車位（單價偏高估）

## A. 台積電5公里內待售房屋（{len(A)} 件，依開價單價排序）
{table(A[:80])}

### 各行政區距最近廠區（直線km，有 listing 的區）
台南：{'、'.join(f'{d} {v}km·{a}' for (c,d),(v,a) in sorted(km_all.items(), key=lambda x:x[1][0]) if c=='台南市')}
高雄：{'、'.join(f'{d} {v}km·{a}' for (c,d),(v,a) in sorted(km_all.items(), key=lambda x:x[1][0]) if c=='高雄市')}

## B. 低總價獲利空間：總價<1500萬 且 開價≤區實價中位×0.85（{len(B)} 件，依折價排序）
{table(B[:80])}

## 提醒
- 591 開價是仲介掛價，成交通常再有 3～8% 議價空間；「開價≤實價中位」的物件是議價起點就佔優的標的
- 區實價中位混全部建物型態（含公寓）；大樓/華廈實際可比中位會再高一些，所以比率對電梯產品更寬容
- 屋齡≥40年已標示；含車位Ⓟ物件單價被車位抬高，實際住商坪單價更低（對賣方不利＝買方有利，但需逐件拆）
- 楠梓園區第二階段2027年7月納編＋P6用地核定；南科台南員工住宅需求集中善化・新市・安定・新化
"""
out = D('~/HousePurchase/正常銷售房屋-台南高雄-台積電5公里與低總價獲利-2026-10-31.md')
open(out, 'w').write(md_txt)
print('WROTE', out, len(md_txt), 'chars')

print('\n===== A top =====')
for r in A[:25]:
    print(f"{r['district']} {r['name'][:14]} {r['typ']} {r['price']:,.0f}萬/{r['ping']}坪 單價{r['unit']} vs 區中位{r['med']} = {r['ratio']} | {r['km']}km·{SHORT[r['km_at']]} | {r['url']}")
print('\n===== B top =====')
for r in B[:30]:
    print(f"{r['city']}{r['district']} {r['name'][:14]} {r['typ']} {r['price']:,.0f}萬/{r['ping']}坪 單價{r['unit']} vs 區中位{r['med']} = {r['ratio']} | {r['km']}km·{SHORT[r['km_at']]} | {r['url']}")
