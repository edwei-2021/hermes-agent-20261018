# 任務3B 實價分母重構（Ed 11-03：必為附近同類型、≤2km；禁行政區中位）
# 輸入 rows3b.json + typ3b.json + geo_pool/{tn,ks}_bld.pkl（3年買賣池門牌定位）+ lvr 土地池
# 輸出 near3b.json {url: {med, n, lv, top3:[{unit,ping,ymd,dist_m,addr,id}], side}}
import json, os, sys, pickle, re, math
sys.path.insert(0, os.path.expanduser('~/.hermes/cache/scratch/b3'))
from geonear import near_med, hav, POOL

D = lambda p: os.path.expanduser(p)
B = D('~/.hermes/cache/scratch/b3')
CITY = {'台南市': 'tn', '高雄市': 'ks'}
WIN = 1121104  # 3年窗（民國 yyyymmdd）

rows = json.load(open(f'{B}/rows3b.json'))
TY = json.load(open(f'{B}/typ3b.json'))

GP = {c: pickle.load(open(f'{POOL}/{f}_bld.pkl', 'rb')) for c, f in CITY.items()}
LND = {c: pickle.load(open(f'{D("~/.hermes/cache/lvr")}/lvr_{f}.pkl', 'rb'))[1] for c, f in CITY.items()}

def duan(s):
    # 段名不含市/區/段字；避免把「台南市七股區七股段」整段吃進來（Ed 11-03 除錯修正）
    m = re.search(r'([^市區段]{1,6}段)(?![\d]*巷)', s or '')
    return m.group(1) if m else None

def side_land(txt):
    t = txt or ''
    if any(k in t for k in ('農', '田', '林', '園', '牧', '養')): return '農林'
    if any(k in t for k in ('住宅', '建工', '工業', '商', '村', '住')): return '建地'
    return None

def land_side_of_pool(r):
    if r.get('非都市土地使用編定') or r.get('非都市土地使用分區'):
        return side_land((r.get('非都市土地使用分區') or '') + (r.get('非都市土地使用編定') or '')) or '非都其他'
    u = r.get('都市土地使用分區') or ''
    return side_land(u) or ('都市其他' if u else None)

def ymd_int(s):
    try: return int(str(s))
    except Exception: return 0

out = {}
cnt_h = cnt_l = no_h = no_l = 0
for t in rows:
    url, city = t['url'], t['city']
    if t['kind'] == '房屋':
        cnt_h += 1
        ll = t.get('ll')
        ty = (TY.get(url) or {}).get('typ')
        ty = ty.replace('(推定)', '') if ty else None
        ping = t.get('ping')
        med, n, lv = near_med(GP[city], ll[0], ll[1], ty, ping, R=2000, win_ymd=WIN) if ll else (None, 0, None)
        top3 = []
        if ll and med is not None:
            cand = []
            for q in GP[city]:
                if q['ymd'] < WIN: continue
                if ty and q['typ'] != ty and q['typ'] not in ({'電梯大樓', '華厦', '華廈'} if ty in ('電梯大樓', '華廈') else {ty}): continue
                if ping and not (ping * 0.55 <= q['ping'] <= ping * 1.8): continue
                m = hav(ll[0], ll[1], q['lat'], q['lng'])
                if m <= 2000: cand.append((m, q))
            cand.sort(key=lambda x: x[0])
            top3 = [{'unit': q['unit'], 'ping': q['ping'], 'ymd': q['ymd'], 'dist_m': int(m),
                     'addr': q['addr'], 'id': q['id'], 'bt': q['bt']} for m, q in cand[:3]]
        out[url] = {'med': med, 'n': n, 'lv': lv, 'top3': top3, 'typ': ty}
        if med is None: no_h += 1
    else:
        cnt_l += 1
        a = (t.get('addr') or '') + ' ' + (t.get('name') or '')
        dk = duan(a)
        dist = (t.get('district') or '').replace(city, '')
        tz = side_land(t.get('zone') or '')
        vals, cand = [], []
        if dk:
            for r in LND[city]:
                if (r.get('鄉鎮市區') or '') != dist: continue
                if ymd_int(r.get('交易年月日')) < WIN: continue
                ad = r.get('土地位置建物門牌') or ''
                if not ad.startswith(dk) and dk not in ad: continue
                if tz and land_side_of_pool(r) not in (tz, None): continue
                u, p = r.get('_unit'), r.get('_ping')
                if not u or not p or u <= 0 or p <= 0: continue
                vals.append(u)
                cand.append({'unit': round(u, 2), 'ping': round(p, 2), 'ymd': ymd_int(r.get('交易年月日')),
                             'addr': ad, 'id': r.get('編號'), 'dist_m': None})
        if len(vals) >= 3:
            vals.sort()
            cand.sort(key=lambda x: -x['ymd'])
            out[url] = {'med': round(vals[len(vals) // 2], 2), 'n': len(vals),
                        'lv': f'同段同類3年({dk})', 'top3': cand[:3], 'side': tz}
        else:
            out[url] = {'med': None, 'n': len(vals), 'lv': '同段參考不足', 'top3': [], 'side': tz}
            no_l += 1

json.dump(out, open(f'{B}/near3b.json', 'w'), ensure_ascii=False)
print(f'NEAR DONE 房屋 {cnt_h}(不足 {no_h}) 土地 {cnt_l}(不足 {no_l})')
import collections
print(collections.Counter(v['lv'] for v in out.values()).most_common(8))
