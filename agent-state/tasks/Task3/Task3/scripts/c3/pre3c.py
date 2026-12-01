# 3C 前置：池過濾(≤1500萬、非持分)、土地類別預判、區 centroid→廠圈候選區、A組預選 top80/市
import json, os, sys, re, math, pickle, subprocess, time, urllib.parse, collections

D = lambda p: os.path.expanduser(p)
SRC = D('~/Task3/data/scan_land_1104')
B = os.path.dirname(os.path.abspath(__file__))
CITY = {'台南市': 'tn', '高雄市': 'ks'}
WIN = 1121104  # 3年窗（民國 yyyymmdd）
FABS = json.load(open(D('~/共同任務A/fab_bounds.json')))

def hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0]) * math.cos(b[0]) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))

def side_pre(r):
    lt = r.get('ltype') or ''
    t = (r.get('title') or '') + '|' + '|'.join(r.get('tags') or [])
    if any(k in lt for k in ('農', '林', '養殖', '漁', '牧', '山坡', '旱', '墳', '墓')): return 'O'
    if any(k in lt for k in ('建地', '住宅用地', '商業用地', '工業用地', '特定事業', '倉儲')): return 'B'
    if any(k in t for k in ('山坡', '林地', '森林', '農地', '養殖', '魚塭', '漁塭', '果園', '竹林', '農牧', '畜牧', '田段', '水田')): return 'O'
    if any(k in t for k in ('建地', '乙建', '甲建', '建築用地', '住宅用地', '商業用地', '工業用地')): return 'B'
    return 'B' if r.get('urban') == '都市土地' else 'O'

def land_side_of_pool(r):
    if r.get('非都市土地使用編定') or r.get('非都市土地使用分區'):
        z = (r.get('非都市土地使用分區') or '') + (r.get('非都市土地使用編定') or '')
        if any(k in z for k in ('農', '田', '林', '園', '牧', '養')): return '農林'
        if any(k in z for k in ('住宅', '建工', '工業', '商', '村', '住', '建築')): return '建地'
        return '非都其他'
    u = r.get('都市土地使用分區') or ''
    if any(k in u for k in ('農', '田', '林', '園', '牧', '養')): return '農林'
    if any(k in u for k in ('住宅', '建工', '工業', '商', '村', '住', '建築', '工')): return '建地'
    return '都市其他' if u else None

CENT = f'{B}/cent3c.json'
cent = json.load(open(CENT)) if os.path.exists(CENT) else {}

def district_centroid(city, dist):
    k = city + dist
    if k in cent: return cent[k]
    q = urllib.parse.quote(k)
    pt = None
    try:
        out = subprocess.run(['curl', '-sS', '-m', '25', '-A', 'hermes/1.0',
            f'https://nominatim.openstreetmap.org/search?format=json&limit=1&q={q}'],
            capture_output=True, text=True, timeout=30).stdout
        j = json.loads(out)
        pt = [float(j[0]['lat']), float(j[0]['lon'])] if j else None
    except Exception:
        pt = None
    time.sleep(1.2)
    if not pt:
        try:
            out = subprocess.run(['curl', '-sS', '-m', '25',
                f'https://photon.komoot.io/api/?q={q}&limit=1&lang=zh'],
                capture_output=True, text=True, timeout=30).stdout
            f = json.loads(out).get('features') or []
            if f: pt = [f[0]['geometry']['coordinates'][1], f[0]['geometry']['coordinates'][0]]
        except Exception:
            pt = None
        time.sleep(0.6)
    if pt and not (22.0 < pt[0] < 23.6 and 119.6 < pt[1] < 121.0): pt = None
    cent[k] = pt
    return pt

def main(city):
    rows = [json.loads(l) for l in open(f'{SRC}/{city}.jsonl')]
    pool = []
    for r in rows:
        if not (0 < r['price'] <= 1500) or r['ping'] <= 0: continue
        t = r['title'] or ''
        if re.search(r'持分|共有', t): continue
        r = dict(r)
        r['unit'] = round(r['price'] / r['ping'], 3)
        r['side'] = side_pre(r)
        pool.append(r)
    # 區×類 區中位（僅預排用；正選分母＝同段同類 near3c）
    _, L = pickle.load(open(f"{D('~/.hermes/cache/lvr')}/lvr_{CITY[city]}.pkl", 'rb'))
    def ymd(s):
        try: return int(str(s))
        except Exception: return 0
    dm = collections.defaultdict(list)
    for q in L:
        if ymd(q.get('交易年月日')) < WIN: continue
        u, p = q.get('_unit'), q.get('_ping')
        if not u or not p or u <= 0 or p <= 0: continue
        s = land_side_of_pool(q)
        if s in ('農林', '建地'):
            dm[(q.get('鄉鎮市區'), 'O' if s == '農林' else 'B')].append(u)
    dmed = {k: sorted(v)[len(v) // 2] for k, v in dm.items() if len(v) >= 3}
    for r in pool:
        m = dmed.get((r['dist'], r['side']))
        r['pre'] = round(r['unit'] / m, 3) if m else None
    A = sorted([r for r in pool if r['pre'] is not None], key=lambda x: x['pre'])[:80]
    # B 組候選區：區 centroid → 任一亮心 ≤8.5km
    anchors = [(f['fab'], f['lat'], f['lon']) for f in FABS[city]]
    cand_d = {}
    for dist in sorted({r['dist'] for r in pool}):
        pt = district_centroid(city, dist)
        if not pt: continue
        d = min(hav(pt, (a[1], a[2])) for a in anchors)
        if d <= 11: cand_d[dist] = round(d, 2)
    Bc = [r for r in pool if r['dist'] in cand_d]
    json.dump(cent, open(CENT, 'w'), ensure_ascii=False)
    out = json.load(open(f'{B}/cands3c.json')) if os.path.exists(f'{B}/cands3c.json') else {}
    out[city] = {'A': A, 'B': Bc, 'cand_districts': cand_d, 'pool_n': len(pool)}
    json.dump(out, open(f'{B}/cands3c.json', 'w'), ensure_ascii=False)
    urls = {r['url'] for r in A} | {r['url'] for r in Bc}
    print(city, 'pool', len(pool), 'A', len(A), 'B-cand', len(Bc), 'fetch', len(urls), 'candD', cand_d)

if __name__ == '__main__':
    for c in sys.argv[1:] or ['台南市', '高雄市']:
        main(c)
