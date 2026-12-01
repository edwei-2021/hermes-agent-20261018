# 5A-4b 幾何正典：OSM addr 節點 geocode ＋ 300m圓(合江街55巷31號) ∪ Ed四邊形
import json, re, math, unicodedata, os
D = '/home/kevin/Task5/data/t5a4/'
CLAT, CLNG = 25.056948, 121.540387      # OSM 合江街55巷31號（四源交叉定錨）
R = 300.0
RECT = (25.054295, 121.537844, 25.060235, 121.543614)  # (lat_min,lng_min,lat_max,lng_max)

def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '').translate(str.maketrans('０１２３４５６７８９', '0123456789'))

_A = json.load(open(D + 'osm_addr.json', encoding='utf-8'))
IDX = {}
for k, v in _A.items():
    road, _, lane = k.partition('|')
    rows = []
    for hn, la, lo in v:
        m = re.match(r'(\d+)', hn)
        rows.append((int(m.group(1)) if m else -1, hn, la, lo))
    IDX[(road, lane)] = rows

def _hno(hn):
    m = re.match(r'(\d+)', hn)
    return int(m.group(1)) if m else -1

def _side(pts, hao):
    """同側(奇偶)優先、線性插值；回 (lat,lng,mode)"""
    odd = hao % 2
    sp = [p for p in pts if p[0] > 0 and p[0] % 2 == odd]
    if len(sp) < 2: sp = [p for p in pts if p[0] > 0]
    if not sp: return None
    sp.sort()
    if hao <= sp[0][0]: return (sp[0][2], sp[0][3], '端點')
    if hao >= sp[-1][0]: return (sp[-1][2], sp[-1][3], '端點')
    for i in range(len(sp) - 1):
        a, b = sp[i], sp[i + 1]
        if a[0] <= hao <= b[0] and b[0] > a[0]:
            t = (hao - a[0]) / (b[0] - a[0])
            return (a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t, '插值')
    return None

WAY = json.load(open('/home/kevin/Task5/data/t5a4/osm_way.json', encoding='utf-8'))

def geo(addr):
    """OSM addr:street 常含全巷名(合江街55巷)。回 (lat,lng,精度) 或 None"""
    a = N(addr)
    m = re.search(r'((?:(?!市|區)[一-龥]){1,10}?(?:路|街|道|公路)(?:[一二三四五六七八九]段)?)(?:(\d+)巷)?(?:(\d+)弄)?(?:(\d+)(?:之\d+)?號)?', a)
    if not m: return None
    road, lane, nong = m.group(1), m.group(2) or '', m.group(3) or ''
    hao = int(m.group(4)) if m.group(4) else None
    cands = []
    if lane and nong: cands += [road + lane + '巷' + nong + '弄', road + lane + '巷', road]
    elif lane: cands += [road + lane + '巷', road]
    else: cands += [road]
    for i, c in enumerate(cands):
        pts = IDX.get((c, '')) or IDX.get((c, None))
        if not pts:
            pts = next((v for (r2, l2), v in IDX.items() if r2 == c and not l2), None)
        if pts:
            if hao:
                ex = [p for p in pts if p[0] == hao]
                if ex: return (ex[0][2], ex[0][3], '門牌')
                if i == 0:
                    r = _side(pts, hao)
                    if r: return (r[0], r[1], '插值:' + c)
            la = sum(p[2] for p in pts) / len(pts); lo = sum(p[3] for p in pts) / len(pts)
            return (la, lo, '中點:' + c)
        if c in WAY:
            cs = WAY[c]
            return (sum(p[0] for p in cs) / len(cs), sum(p[1] for p in cs) / len(cs), '巷弄中心:' + c)
    return None

def dist(lat, lng): return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)

def in_rect(lat, lng, pad=0):
    return (RECT[0] - pad) <= lat <= (RECT[2] + pad) and (RECT[1] - pad) <= lng <= (RECT[3] + pad)

def area(lat, lng):
    """回 (範圍標籤, 距中心m) 或 (None, m)"""
    dd = dist(lat, lng)
    c3 = dd <= R
    cr = in_rect(lat, lng)
    if c3 and cr: return '300m∩四邊形', round(dd)
    if cr: return '四邊形', round(dd)
    if c3: return '300m', round(dd)
    return None, round(dd)

def lane_table():
    """範圍內(含100m緩衝)巷段清單"""
    rows = []
    for (road, lane), pts in IDX.items():
        best = min(dist(p[2], p[3]) for p in pts)
        inr = any(in_rect(p[2], p[3], pad=100) for p in pts) or best <= R + 100
        if inr:
            rows.append({'road': road, 'lane': lane, 'n': len(pts), 'min_m': round(best)})
    rows.sort(key=lambda x: x['min_m'])
    return rows

if __name__ == '__main__':
    t = geo('台北市中山區合江街55巷31號')
    print('55巷31號 →', t, 'dist', dist(*t[:2]))
    print('55巷13號 →', geo('合江街55巷13號'), '19號 →', geo('合江街55巷19號'))
    print('105巷8號 →', geo('合江街105巷8號'), '(OSM真值約 25.05975,121.53975)')
    print('龍江路229巷7弄12號 →', geo('台北市中山區龍江路229巷7弄12號'))
    print('南京東路三段194巷 →', geo('南京東路三段194巷'))
    lt = lane_table()
    json.dump(lt, open(D + 'lanes_area_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('範圍內巷段', len(lt))
    for x in lt[:25]: print(x['min_m'], x['road'], x['lane'], 'n=%d' % x['n'])
