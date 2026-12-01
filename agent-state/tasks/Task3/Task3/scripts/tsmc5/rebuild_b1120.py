# 重建 tsmc5 工作集到持久目錄（scratch TTL 曾清掉 11-01 版，Ed 教訓：工作資料勿放 scratch）
# fab_anchors.json ← ~/共同任務A/fab_bounds.json（OSM 廠區質心正典）
# medians.json     ← geo_pool tn_bld/ks_bld 實價池（近3年、門牌級），dist|typ 與 city|typ 中位每坪
import json, os, pickle, statistics

D = os.path.expanduser
B = D('~/Task3/data/tsmc5')
os.makedirs(f'{B}/scan3A', exist_ok=True)

fb = json.load(open(D('~/共同任務A/fab_bounds.json')))
anchors = {}
for city, arr in fb.items():
    for e in arr:
        key = e['fab'].split('（')[0]
        anchors[key] = {'lat': e['lat'], 'lon': e['lon'], 'city': city, 'name': e['fab']}
json.dump(anchors, open(f'{B}/fab_anchors.json', 'w'), ensure_ascii=False, indent=1)
print('fab_anchors:', list(anchors))

MAP = {'台南市': 'tn_bld', '高雄市': 'ks_bld'}
CUT = 1121120  # 近3年


def norm(bt, typ):
    b = str(bt or '')
    if b.startswith('住宅大樓'): return '電梯大樓'
    if b.startswith('華廈'): return '華廈'
    if b.startswith('公寓'): return '公寓'
    if b.startswith('透天'): return '透天厝'
    return typ if typ in ('電梯大樓', '華廈', '透天厝', '公寓') else None


med = {}
for city, p in MAP.items():
    rows = pickle.load(open(D(f'~/.hermes/cache/geo_pool/{p}.pkl'), 'rb'))
    by = {}
    for r in rows:
        if r.get('ymd', 0) < CUT: continue
        u = r.get('unit')
        t = norm(r.get('bt'), r.get('typ'))
        if not u or not t or u <= 0 or u > 200: continue
        by.setdefault((r['dist'], t), []).append(u)
        by.setdefault(('CITY', t), []).append(u)
    med[city] = {'dist': {f'{d}|{t}': round(statistics.median(v), 2) for (d, t), v in by.items() if d != 'CITY' and len(v) >= 5},
                 'city': {t: round(statistics.median(v), 2) for (d, t), v in by.items() if d == 'CITY'}}
    print(city, 'dist cells', len(med[city]['dist']), 'city', med[city]['city'])
json.dump(med, open(f'{B}/medians.json', 'w'), ensure_ascii=False, indent=1)
print('MEDIANS-OK')
