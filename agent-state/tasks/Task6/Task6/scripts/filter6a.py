# 任務6A：篩選＋距離計算
# 條件：公寓、詳情頁 wfloor==4 且 wallfloor==4、總價≤3000萬、頂加/鼎佳族 keyword（標題或備註原文）、
#       最近「境內路線」捷運站直線≤800m（紅/綠/橘/藍/貓空纜車；純文湖線排除；機場捷運不算）
import json, math, re, csv, os
from collections import defaultdict

OUT = os.path.expanduser('~/Task6/data/6a')

# 1) 站點
sts = [s for s in json.load(open(OUT + '/stations6a.json')) if s.get('scope')]

def hav(la1, lo1, la2, lo2):
    p = math.pi / 180
    dla = (la2 - la1) * p
    dlo = (lo2 - lo1) * p
    a = math.sin(dla/2)**2 + math.cos(la1*p)*math.cos(la2*p)*math.sin(dlo/2)**2
    return 6371008.8 * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

# 2) 巷弄平均座標 fallback（data.taipei 門牌池）
lane_geo = {}
try:
    import pyproj
    tr = pyproj.Transformer.from_crs('EPSG:3826', 'EPSG:4326', always_xy=True)
    with open('/mnt/d/h-data/geo/tpe_door_202611.csv', encoding='utf-8-sig') as fh:
        acc = defaultdict(list)
        for row in csv.DictReader(fh):
            key = (row['鄉鎮市區代碼'], row['街路段'], row.get('巷') or '')
            try:
                acc[key].append((float(row['橫座標']), float(row['縱座標'])))
            except Exception:
                pass
        for k, pts in acc.items():
            xs = sum(p[0] for p in pts) / len(pts)
            ys = sum(p[1] for p in pts) / len(pts)
            lane_geo[k] = tr.transform(xs, ys)
except Exception as e:
    print('lane fallback unavailable:', e)

CODE = {'63000010':'松山區','63000020':'信義區','63000030':'大安區','63000040':'中山區','63000050':'中正區','63000060':'大同區','63000070':'萬華區','63000080':'文山區','63000090':'南港區','63000100':'內湖區','63000110':'士林區','63000120':'北投區'}
RCODE = {v: k for k, v in CODE.items()}

def geocode(addr):
    # addr 例 台北市信義區大道路28巷 (無號)
    m = re.search(r'台北市(.{2,3}區)(.+?)(?:巷|街|路)(\d+巷)?', addr or '')
    if not m:
        return None
    dist = m.group(1)
    road = addr.split(dist, 1)[1]
    # 拆 路名 + 巷
    mm = re.match(r'(.+?(?:路|街|道|坡)(?:\d+段)?)(\d+巷.*)?', road)
    if not mm:
        return None
    r0 = mm.group(1)
    lane = ''
    if mm.group(2):
        ml = re.match(r'(\d+巷)', mm.group(2))
        lane = ml.group(1) if ml else ''
    g = lane_geo.get((RCODE.get(dist, ''), r0, lane))
    if g is None and lane:
        g = lane_geo.get((RCODE.get(dist, ''), r0, ''))
    if g:
        return {'lat': g[1], 'lng': g[0], 'method': '巷平均'}
    return None

# 3) 詳情彙整（同 id 取最完整一筆）
best = {}
for ln in open(OUT + '/det6a.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
    except Exception:
        continue
    hid = r.get('id')
    score = (r.get('ok', False), 'desc' in r, 'lat' in r, 'qz' in r)
    if hid not in best or score > best[hid][0]:
        best[hid] = (score, r)
rows = [v[1] for v in best.values()]
print('unique details:', len(rows))

KW_STRONG = re.compile(r'(鼎加|鼎佳|頂加|頂佳|頂家|頂嘉|頂層加蓋|屋頂加蓋|頂樓加蓋|樓頂加蓋)')
KW_WEAK = re.compile(r'(加蓋|加盖)')

def snippet(text, rx):
    m = rx.search(text or '')
    if not m:
        return None
    a = max(0, m.start() - 12)
    b = min(len(text), m.end() + 16)
    return ('…' if a else '') + text[a:b].strip() + ('…' if b < len(text) else '')

kept = []
stats = defaultdict(int)
try:
    stats['scanned'] = sum(1 for _ in open(OUT + '/scan6a.jsonl'))
except Exception:
    pass
for r in rows:
    if not r.get('ok'):
        stats['fetch_fail'] += 1
        continue
    if r.get('state') not in (None, '', 1, '1', '刊登中'):
        pass
    wf, waf = r.get('wfloor'), r.get('wallfloor')
    if waf is not None and waf != 4:
        stats['not4f_total'] += 1
        continue
    if wf is not None and wf != 4:
        stats['not4f_cur'] += 1
        continue
    if (r.get('price') or 99999) > 3000:
        stats['price'] += 1
        continue
    if (r.get('qz') or 0) < 18:
        stats['qz_lt18'] += 1
        continue
    title = r.get('title') or ''
    desc = r.get('desc') or ''
    src = []
    s1 = snippet(title, KW_STRONG)
    if s1:
        src.append(('標題', s1))
    s2 = snippet(desc, KW_STRONG)
    if s2:
        src.append(('備註', s2))
    if not src:
        s3 = snippet(title, KW_WEAK) or snippet(desc, KW_WEAK)
        if s3:
            src.append(('泛加蓋', s3))
    if not src:
        stats['no_keyword'] += 1
        continue
    kind = 'strong' if any(t != '泛加蓋' for t, _ in src) else 'weak'
    # 座標
    geo_m = '591座標'
    la, lo = r.get('lat'), r.get('lng')
    if not la:
        g = geocode(r.get('addr') or r.get('address') or '')
        if g:
            la, lo, geo_m = g['lat'], g['lng'], g['method']
    if not la:
        stats['no_geo'] += 1
        r['no_keyword_kind'] = kind
        kept.append({**r, 'dist': None, 'src': src, 'kind': kind, 'note': '無座標'})
        continue
    ds = sorted((hav(la, lo, s['lat'], s['lon']), s) for s in sts)[:2]
    d0, st0 = ds[0]
    # 591 pin 與巷弄 centroid 相差過大 → 改採巷平均定位
    g2 = geocode(r.get('addr') or r.get('address') or '')
    if g2 and hav(la, lo, g2['lat'], g2['lng']) > 1200:
        la, lo = g2['lat'], g2['lng']
        geo_m = '巷平均(591定位與地址相差過大)'
        ds = sorted((hav(la, lo, s['lat'], s['lon']), s) for s in sts)[:2]
        d0, st0 = ds[0]
    kept.append({**r, 'lat': la, 'lng': lo, 'geo_method': geo_m,
                 'dist': round(d0), 'station': st0['name'], 'lines': st0['lines'],
                 'dist2': round(ds[1][0]), 'station2': ds[1][1]['name'],
                 'src': src, 'kind': kind})
print('stats:', dict(stats))
in800 = [k for k in kept if k.get('dist') is not None and k['dist'] <= 800]
print('total kept with kw:', len(kept), '≤800m:', len(in800), 'strong:', sum(1 for k in in800 if k['kind'] == 'strong'))

# 實體去重（同座標同價格同坪數）
groups = defaultdict(list)
for k in in800:
    key = (round(k['lat'], 5), round(k['lng'], 5), k.get('price'), round(k.get('qz') or 0, 1))
    groups[key].append(k)
dupe = sum(len(v) - 1 for v in groups.values())
print('physical units:', len(groups), 'dup listing rows:', dupe)
for k in kept:
    k['kw'] = '／'.join(f'{a}：{b}' for a, b in k.get('src', []))
    k['kw_strong'] = k.get('kind') == 'strong'
    k['unit'] = k.get('unitprice')
json.dump({'rows': kept, 'stats': dict(stats), 'units': {str(k): [x['id'] for x in v] for k, v in groups.items()}},
          open(OUT + '/filter6a.json', 'w'), ensure_ascii=False, indent=1)
for k in sorted(in800, key=lambda x: x['dist'])[:12]:
    print(k['id'], k['dist'], k['station'], k.get('addr'), k.get('price'), k.get('qz'), k['kind'], '|', k['src'][0][1][:26])
