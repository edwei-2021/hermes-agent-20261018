import json, re, math, time, urllib.request, urllib.parse

CENTER = (24.8157103, 120.9695974)
def dist_m(lat, lon):
    dx = (lon-CENTER[1])*111320*math.cos(math.radians(CENTER[0]))
    dy = (lat-CENTER[0])*110574
    return math.hypot(dx, dy)

ROAD_GEO = json.load(open('/home/kevin/Task1212/data/road_geo.json'))
extra = {}

def photon(q):
    url = 'https://photon.komoot.io/api/?' + urllib.parse.urlencode({'q': q, 'lang': 'zh-TW'})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        return json.loads(urllib.request.urlopen(req, timeout=12).read()).get('features', [])
    except Exception:
        return None

def road_lane(addr):
    a = re.sub(r'^新竹市?|^北區|^東區|^香山區|^新竹', '', addr)
    m = re.match(r'(.+?(?:路|街|道|段|坡|間|平))(?:之\d+)?(?:([0-9一二三四五六七八九十]+)巷)?', a)
    if not m: return None, None
    road = m.group(1)
    lane = (m.group(2)+'巷') if m.group(2) else ''
    return road, road+lane

def geo_road(road, lane):
    for k in (lane, road):
        if k in ROAD_GEO: return ROAD_GEO[k]['d_m']
        if k in extra: return extra[k]
    # 補 geocode（巷優先→路）
    for k in (lane, road):
        if not k: continue
        feats = photon('新竹市'+k)
        time.sleep(0.55)
        if feats:
            hit = None
            for ft in feats:
                lon, lat = ft['geometry']['coordinates']
                if 24.75 < lat < 24.90 and 120.90 < lon < 121.03:
                    hit = round(dist_m(lat, lon)); break
            extra[k] = hit
            if hit is not None: return hit
    return None

rows = [json.loads(l) for l in open('/home/kevin/Task1212/data/sale_pool.jsonl')]
cand, nocand_geo, nomatch = [], 0, 0
seen = set()
for r in rows:
    if r.get('type') != 2: continue
    area = r.get('area') or 0
    try: area = float(area)
    except Exception: continue
    if area < 15: continue
    sn = (r.get('street_name') or '').strip()
    if not sn: continue
    hid = str(r.get('houseid'))
    if hid in seen: continue
    seen.add(hid)
    road, lane = road_lane(sn)
    if not road:
        nomatch += 1; continue
    d = geo_road(road, lane)
    if d is None:
        nocand_geo += 1; continue
    if d <= 1300:
        cand.append({'houseid': hid, 'd_road_m': d, 'road': lane or road,
                     'title': r.get('title'), 'area': area,
                     'price': r.get('price'), 'build_purpose': r.get('build_purpose'),
                     'street_name': sn, 'posttime': r.get('posttime')})
json.dump(extra, open('/home/kevin/Task1212/data/road_geo_extra591.json','w'), ensure_ascii=False)
cand.sort(key=lambda x: x['d_road_m'])
json.dump(cand, open('/home/kevin/Task1212/data/cand_591.json','w'), ensure_ascii=False, indent=1)
print('池 type2 且≥15坪且有路段:', len(seen), '路段無法geocode:', nocand_geo, '解析失败:', nomatch)
print('路段距離≤1300m 候選:', len(cand))
