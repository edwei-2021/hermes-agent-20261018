import sqlite3, re, unicodedata, statistics, math

CENTER = (24.8104609, 120.9697921)  # 水田街206巷47號（新竹市民政局門牌坐標，光田里）
_DB = '/home/kevin/Task1212/data/hszcity_door.db'
_con = sqlite3.connect(_DB)
_FW = str.maketrans('０１２３４５６７８９', '0123456789')

def clean(addr):
    a = (addr or '').translate(_FW)
    a = unicodedata.normalize('NFKC', a)
    a = re.sub(r'\s+', '', a)
    # 去掉城市/區/里前綴（LVR 常重複「新竹市」）
    a = re.sub(r'^(台湾)?(新竹市|新竹)?\s*(新竹市)?(北區|東區|香山區)?', '', a)
    a = re.sub(r'^[㐀-鿿]{1,5}(里|段(?!\d))', '', a)
    # 去掉層/樓尾（但保留「之N號」）
    a = re.sub(r'(之\d+)?號.*$', lambda m: (m.group(1) or '') + '號', a)
    return a

_cache = {}
def road_lane_key(a):
    # 回傳 (road, road+lane)
    m = re.match(r'(.+?(?:路|街|道|段|坡))(?:之\d+)?(?:(\d+)巷)?', a)
    if not m:
        return None, None
    road = m.group(1)
    lane = (m.group(2) + '巷') if m.group(2) else ''
    return road, road + lane

def _dbrow(sql, args):
    return _con.execute(sql, args).fetchall()

def geocode(addr):
    """→ (lat, lon, level) or None. level ∈ door/lane/road"""
    a = clean(addr)
    if not a:
        return None
    if a in _cache:
        return _cache[a]
    r = None
    # 1) 門牌精確（含/不含「之」）
    base = re.sub(r'之\d+號$', '號', a)
    rows = _dbrow("SELECT lat,lon FROM door WHERE addr=? OR addr=?", (a, base))
    if rows:
        lat, lon = rows[0]
        r = (lat, lon, 'door')
    if r is None:
        road, lane = road_lane_key(a)
        # 2) 巷弄級：取該巷 centroid
        if lane:
            rows = _dbrow("SELECT lat,lon FROM door WHERE addr LIKE ?", (lane + '%',))
            if len(rows) >= 1:
                r = (statistics.fmean(x[0] for x in rows), statistics.fmean(x[1] for x in rows), 'lane')
        # 3) 道路級：取該路段 centroid（排除「X巷」誤入需路名後非digit開頭巷號）
        if r is None and road:
            rows = _dbrow("SELECT lat,lon FROM door WHERE addr LIKE ?", (road + '%',))
            # 若路名太短易誤收，要求至少 3 字
            if len(rows) >= 1 and len(road) >= 2:
                r = (statistics.fmean(x[0] for x in rows), statistics.fmean(x[1] for x in rows), 'road')
    _cache[a] = r
    return r

def dist_m(lat, lon):
    dx = (lon - CENTER[1]) * 111320 * math.cos(math.radians(CENTER[0]))
    dy = (lat - CENTER[0]) * 110574
    return math.hypot(dx, dy)

def addr_dist(addr):
    g = geocode(addr)
    if not g:
        return None
    return dist_m(g[0], g[1]), g[2]

if __name__ == '__main__':
    tests = ['新竹市北區水田街206巷47號', '新竹市新竹市三民路６號２樓',
             '新竹市北區水田街206巷12號', '新竹市東區經國路一段100號',
             '新竹市北區光田里水田街206巷47號', '新竹市北大路300號',
             '新竹市竹光路50號']
    for t in tests:
        d = addr_dist(t)
        print(f'{t:40s} clean={clean(t):20s} -> {d}')
