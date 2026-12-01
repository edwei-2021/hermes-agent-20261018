# 附近同類型實價引擎（Ed 11-03 規則：參考必為 2km 內同類型成交，禁行政區中位）
# 1) geonear.py geo — 實價買賣池 → 門牌定位（door.db），產 ~/.hermes/cache/geo_pool/{ks,tn}_bld.pkl
# 2) near_med(...) — 依座標+類型+坪數取半徑內中位
import pickle, os, sys, math, datetime, re

POOL = os.path.expanduser('~/.hermes/cache/geo_pool')
LV = os.path.expanduser('~/.hermes/cache/lvr')

def typ_of(bt):
    bt = bt or ''
    if '透天' in bt or '農舍' in bt: return '透天厝'
    if '電梯' in bt: return '電梯大樓'
    if '華廈' in bt: return '華廈'
    if '公寓' in bt: return '公寓'
    return None

FAMILY = {'電梯大樓': {'電梯大樓', '華廈'}, '華廈': {'電梯大樓', '華廈'},
          '公寓': {'公寓'}, '透天厝': {'透天厝'}}

def ymd_int(s):
    try: return int(str(s))
    except Exception: return 0

def geo_pool(code):
    sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
    from door_geo import DoorDB
    db = DoorDB()
    bld, _ = pickle.load(open(f'{LV}/lvr_{code}.pkl', 'rb'))
    t = datetime.date.today()
    def defroc(dt): return int(f'{dt.year-1911:03d}{dt.month:02d}{dt.day:02d}')
    today, win = defroc(t), defroc(t.replace(year=t.year - 3))
    out, hit, miss = [], 0, 0
    for r in bld:
        d = ymd_int(r.get('交易年月日'))
        if not (win <= d <= today): continue
        u, p = r.get('_unit'), r.get('_ping')
        if not u or not p or u <= 0 or p <= 0: continue
        addr = r.get('土地位置建物門牌') or ''
        g = db.geo(addr)
        if not g: miss += 1; continue
        hit += 1
        out.append({'lat': g[0], 'lng': g[1], 'lv': g[2], 'unit': round(u, 2), 'ping': round(p, 2),
                    'ymd': d, 'typ': typ_of(r.get('建物型態')), 'dist': r.get('鄉鎮市區'),
                    'addr': addr, 'id': r.get('編號'), 'bt': r.get('建物型態')})
        if len(out) % 20000 == 0: print(code, 'geoed', len(out), 'miss', miss, flush=True)
    os.makedirs(POOL, exist_ok=True)
    pickle.dump(out, open(f'{POOL}/{code}_bld.pkl', 'wb'))
    print(code, 'DONE geoed', len(out), 'miss', miss, 'rate', round(hit / max(1, hit + miss), 3))

def hav(lat1, lng1, lat2, lng2):
    x = math.sin(math.radians(lat2 - lat1) / 2) ** 2 + \
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(x))

def near_med(recs, lat, lng, typ, ping, R=2000, win_ymd=None):
    """回傳 (med, n, level) — 階梯：同型2km → 電梯同族2km → 同型3km → 不限型3km(標記)；n<3 → (None,..)"""
    if not lat or not lng: return None, 0, None
    ladder = []
    if typ:
        ladder.append(({'same'}, R, '同類型2km'))
        fam = FAMILY.get(typ)
        if fam and fam != {typ}: ladder.append((fam, R, '同類族2km'))
        ladder.append(({'same'}, 3000, '同類型3km'))
    ladder.append((None, 3000, '2-3km不限型(參考)'))
    for tset, r, label in ladder:
        vals = []
        for q in recs:
            if win_ymd and q['ymd'] < win_ymd: continue
            if tset:
                if tset == {'same'}:
                    if q['typ'] != typ: continue
                elif q['typ'] not in tset: continue
            if ping and not (ping * 0.55 <= q['ping'] <= ping * 1.8): continue
            if hav(lat, lng, q['lat'], q['lng']) <= r: vals.append(q['unit'])
        if len(vals) >= 3:
            vals.sort()
            return round(vals[len(vals) // 2], 2), len(vals), label
    return None, 0, '不足'

if __name__ == '__main__':
    if sys.argv[1] == 'geo':
        geo_pool(sys.argv[2])
