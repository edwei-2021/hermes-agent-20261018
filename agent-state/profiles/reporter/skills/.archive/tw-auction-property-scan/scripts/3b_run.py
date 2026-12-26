# 任務3B 第2步：房屋門牌定位＋台積電範圍/折價比率 → rows3b.json
# 依賴: scripts/door_geo.py（DoorDB）; ~/共同任務A/fab_bounds.json
import json, os, sys, importlib.util

B = os.path.expanduser('~/.hermes/cache/scratch/b3')
os.makedirs(B, exist_ok=True)
D = lambda p: os.path.expanduser(p)
SK = D('~/.hermes/skills/tw-auction-property-scan/scripts')
spec = importlib.util.spec_from_file_location('doorlib', f'{SK}/door_geo.py')
dl = importlib.util.module_from_spec(spec); spec.loader.exec_module(dl)

TGT = json.load(open(f'{B}/targets_3b.json'))
FBS = json.load(open(D('~/共同任務A/fab_bounds.json')))
MED = json.load(open(f'{B}/med3b.json'))

def fab_specs(city):
    # 台積電近距定義（Ed 11-03 修訂）：廠區中心質心為圓心、半徑 3km 圓，圓內入選
    return [{'name': f['fab'], 'lat': f['lat'], 'lon': f['lon']} for f in FBS[city]]

def hav(a, b):
    import math
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 6371 * 2 * math.asin(math.sqrt(x))

# 園區地帶鄰區（土地專用：段號無法精確定位，不量距離）
BELT = {'台南市': {'善化區', '安定區', '新市區', '歸仁區'}, '高雄市': {'楠梓區', '橋頭區'}}

DD = dl.DoorDB()
CACHE = f'{B}/geo3b.json'
geo_cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

# OSM 交叉驗證（11-03 加）：門牌來源檔有路名錯位案例（楠梓清豐系列標到惠忠街），
# 每筆房屋一律 OSM 正查；OSM 點與門牌庫點偏差>1.5km 或庫未命中 → 改採 OSM 點
OSMC = f'{B}/osm3b.json'
osm_cache = json.load(open(OSMC)) if os.path.exists(OSMC) else {}
OSMR = f'{B}/osmr3b.json'
osm_rev = json.load(open(OSMR)) if os.path.exists(OSMR) else {}

def osm_lookup(city, addr):
    import urllib.request, urllib.parse, time
    p = dl.parse_addr(dl.norm(addr))
    if not p:
        return None
    d, road, duan, xiang, nong, hao = p
    q = f'{road}{duan}' + (f'{xiang}巷' if xiang else '') + f' {d}, {city}'
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': q, 'format': 'jsonv2', 'limit': 3, 'accept-language': 'zh-TW', 'countrycodes': 'tw'})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'hermes-3b-geolocate'})
        js = json.load(urllib.request.urlopen(req, timeout=25))
        time.sleep(1.2)
        for d0 in js[:2]:
            if road in d0.get('display_name', ''):
                return [float(d0['lat']), float(d0['lon'])]
        # 巷弄查無 → 退回主幹道層級（取該路在該區的中位點，勝於來源錯位點）
        q2 = f'{road}{duan} {d}, {city}'
        url2 = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
            {'q': q2, 'format': 'jsonv2', 'limit': 3, 'accept-language': 'zh-TW', 'countrycodes': 'tw'})
        req2 = urllib.request.Request(url2, headers={'User-Agent': 'hermes-3b-geolocate'})
        js2 = json.load(urllib.request.urlopen(req2, timeout=25))
        time.sleep(1.2)
        for d0 in js2[:2]:
            if road in d0.get('display_name', ''):
                return [float(d0['lat']), float(d0['lon'])]
    except Exception:
        time.sleep(2)
    return None

def osm_reverse_road(ll):
    import urllib.request, urllib.parse, time
    url = 'https://nominatim.openstreetmap.org/reverse?' + urllib.parse.urlencode(
        {'lat': ll[0], 'lon': ll[1], 'format': 'jsonv2', 'accept-language': 'zh-TW'})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'hermes-3b-geolocate'})
        d = json.load(urllib.request.urlopen(req, timeout=25))
        time.sleep(1.2)
        a = d.get('address', {})
        return a.get('road') or a.get('pedestrian') or a.get('footway') or ''
    except Exception:
        time.sleep(2)
        return ''

import re as _re
def road_core(s):
    return _re.sub(r'[路街巷道\d一二三四五六七八九十]+', '', s or '')

rows_all = []
for grp, rows in TGT.items():
    for t in rows:
        t2 = dict(t)
        t2['ll'] = t2['geo_lv'] = None
        if t['kind'] == '房屋':
            key = t['addr']
            if key not in geo_cache:
                r = DD.geo(key)
                geo_cache[key] = [r[0], r[1], r[2]] if r else None
            g = geo_cache[key]
            if key not in osm_cache:
                osm_cache[key] = osm_lookup(t['city'], key)
            o = osm_cache[key]
            p = dl.parse_addr(dl.norm(key))
            road = p[1] if p else ''
            if g:
                # 一律以 OSM 反查驗證路名；來源檔錯位（如楠梓清豐系列標到惠忠街）→ 換 OSM 正查點
                rk = f'{g[0]:.5f},{g[1]:.5f}'
                if rk not in osm_rev:
                    osm_rev[rk] = osm_reverse_road(g[:2])
                rr = osm_rev[rk]
                if rr and road and not (set(road_core(road)) & set(road_core(rr))):
                    if o:
                        t2['ll'] = o; t2['geo_lv'] = 'OSM'
                    else:
                        t2['ll'] = g[:2]; t2['geo_lv'] = '?' + g[2]  # 無 OSM 反證點：保留但降可信
                else:
                    t2['ll'] = g[:2]; t2['geo_lv'] = g[2]
            elif o:
                t2['ll'] = o; t2['geo_lv'] = 'OSM'
        rows_all.append(t2)
json.dump(geo_cache, open(CACHE, 'w'), ensure_ascii=False)
json.dump(osm_cache, open(OSMC, 'w'), ensure_ascii=False)
json.dump(osm_rev, open(OSMR, 'w'), ensure_ascii=False)

for t in rows_all:
    # 比率分母＝行政區實價中位（Ed 11-03 確認②）；行政區無實登資料時退回周邊3年中位並標示
    dk = f"{t['city']}|{t['district'].replace(t['city'], '')}|{t['kind']}"
    t['med_d'] = MED.get(dk)
    base = t['med_d'] or t['med']
    t['ratio'] = round(t['unit'] / base, 2) if base and t['unit'] else None
    t['room'] = round((base - t['unit']) / 10000 * t['ping']) if base and t['ping'] else None
    t['fab'] = None; t['fab_km'] = None; t['inr'] = False
    d = t['district'].replace(t['city'], '')
    if t['kind'] == '房屋':
        for f in fab_specs(t['city']):
            if t['ll']:
                kmv = hav(t['ll'], (f['lat'], f['lon']))
                if kmv <= 3.0:
                    t['inr'] = True
                    if t['fab_km'] is None or kmv < t['fab_km']:
                        t['fab'], t['fab_km'] = f['name'], round(kmv, 1)
    else:
        t['inr'] = d in BELT[t['city']]

n_geo = sum(1 for t in rows_all if t['kind'] == '房屋' and t['ll'])
print(f'房屋定位 {n_geo}/{sum(1 for t in rows_all if t["kind"]=="房屋")}',
      'in_range房屋', sum(1 for t in rows_all if t['kind'] == '房屋' and t['inr']),
      '土地belt', sum(1 for t in rows_all if t['kind'] == '土地' and t['inr']))
json.dump(rows_all, open(f'{B}/rows3b.json', 'w'), ensure_ascii=False, indent=1)
