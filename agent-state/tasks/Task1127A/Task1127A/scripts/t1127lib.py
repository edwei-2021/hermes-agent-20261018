# 1127A 共用函式庫：DoH 解析、座標正典(門牌庫→OSM→Nominatim)、3km判定、解析器
import os, re, sys, json, time, math, socket, sqlite3, subprocess, unicodedata

PY = sys.executable
D = os.environ.get('TASK1127A_DATA') or os.path.expanduser('~/Task1127A/data/')
if not D.endswith('/'):
    D += '/'
os.makedirs(D, exist_ok=True)
CLAT, CLNG = 25.056948, 121.540387  # 合江街55巷31號 OSM正典
R = 3000
DISTRICTS = ['中山區', '大同區', '松山區', '大安區', '中正區', '信義區', '內湖區', '士林區', '南港區']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'

# ── DoH 補丁（WSL 系統 DNS 掛掉時用；curl 走 --doh-url,requests 走這裡）──
def dohpatch():
    _orig = socket.getaddrinfo
    cache = {}
    def resolve(host):
        if host in cache:
            return cache[host]
        try:
            ip = None
            for base in ('https://1.1.1.1/dns-query?name=', 'https://8.8.8.8/resolve?name='):
                out = subprocess.run(['curl', '-s', '-m', '8', '-H', 'accept: application/dns-json',
                                      base + host + '&type=A'], capture_output=True, timeout=12).stdout
                try:
                    for a in json.loads(out).get('Answer', []):
                        if a.get('type') == 1:
                            ip = a['data']; break
                except Exception:
                    pass
                if ip:
                    break
        except Exception:
            ip = None
        cache[host] = ip
        return ip
    def gi(host, port, *a, **k):
        if isinstance(host, str) and not re.match(r'^[\d.]+$', host):
            ip = resolve(host)
            if ip:
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, 0, (ip, port))]
        return _orig(host, port, *a, **k)
    socket.getaddrinfo = gi  # 一律走 DoH（本機 DNS 半死，探測不可靠）
    return True

def http_get(url, headers=None, timeout=25):
    import requests
    h = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}
    if headers:
        h.update(headers)
    return requests.get(url, headers=h, timeout=timeout)

def N(s):
    return unicodedata.normalize('NFKC', str(s or '')).strip()

def dist(lat, lng):
    return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)

# ── pyproj TM97→WGS84 ──
from pyproj import Transformer
_TF = Transformer.from_crs('EPSG:3826', 'EPSG:4326', always_xy=True)

def _twd97(x, y):
    lng, lat = _TF.transform(x, y)
    return lat, lng

# ── 門牌庫 door_taipei.db（民政局實測，11-14版，真值校±3m）──
_DIDX = None
def door_idx():
    global _DIDX
    if _DIDX is None:
        con = sqlite3.connect('file:/mnt/d/h-data/geo/door_taipei.db?mode=ro', uri=True)
        dmap = dict(con.execute('select code,name from district'))
        _DIDX = (dmap, {})
        rows = con.execute('select code,road,xiang,nong,hao,e,n from door')
        idx = _DIDX[1]
        for code, road, xiang, nong, hao, e, n in rows:
            idx[(code, road, xiang, nong, N(hao))] = (e, n)
    return _DIDX

RE_ADDR = re.compile(r'(台?北市)?\s*([一-龥]{2,3}區)?\s*([一-龥0-9\-之]{2,25}?(?:路|街|道))\s*(第?([一二三四五六七八九1-9])段)?\s*(?:(\d{1,4})巷)?\s*(?:(\d{1,3})弄)?\s*(?:之?(\d{1,4}(?:之\d+)?)號?)?')

def geo_door(addr):
    dmap, idx = door_idx()
    # 12-09 修：RE_ADDR 的「台?北市」不認「臺」→「臺北市X區Y路」路名組會吞掉市區字必 MISS。
    # 一律先 臺→台 正規化再解析。
    a = N(addr).replace(' ', '').replace('臺', '台')
    m = RE_ADDR.search(a)
    if not m:
        return None
    dist_name = m.group(2)
    road = m.group(3) or ''
    seg = m.group(5)
    xiang, nong, hao = m.group(6) or '', m.group(7) or '', m.group(8) or ''
    if not road or not hao:
        return None
    # 段併入路段名（台北市門牌路名含「X段」）
    roads = [road + (seg + '段' if seg else ''), road]
    codes = [c for c, nm in dmap.items() if dist_name and dist_name == nm] or list(dmap)
    for rd in roads:
        for code in codes:
            for key in ((code, rd, xiang, nong, hao), (code, rd, xiang, nong, hao.split('之')[0])):
                v = idx.get(key)
                if v:
                    return _twd97(*v) + ('門牌庫',)
    return None

# ── OSM geolib2（中心帶精確/插值）──
sys.path.insert(0, '/home/kevin/Task5/scripts/t5a4b')
import geolib2 as _G

def geo_osm(addr):
    g = _G.geo(N(addr))
    return (g[0], g[1], 'OSM' + str(g[2])) if g else None

# ── Nominatim（最後手段，含快取）──
NOMF = D + 'geo_nom.jsonl'
_nom = None
def geo_nom(addr):
    global _nom
    if _nom is None:
        _nom = {}
        if os.path.exists(NOMF):
            for ln in open(NOMF, encoding='utf-8'):
                v = json.loads(ln); _nom[v['q']] = v.get('r')
    q = N(addr)
    if q in _nom:
        r = _nom[q]
        return tuple(r) if r else None
    url = 'https://nominatim.openstreetmap.org/search?q=' + subprocess.list2cmdline([q]).strip('"') + '&format=jsonv2&limit=1&countrycodes=tw'
    url = 'https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&countrycodes=tw&q=' + \
        subprocess.run(['python3', '-c', 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))', q],
                       capture_output=True).stdout.decode().strip()
    r = None
    try:
        out = subprocess.run(['curl', '-s', '-m', '15', '--doh-url', 'https://1.1.1.1/dns-query',
                              '-A', 'hermes-1127a/1.0 (property scan)', url], capture_output=True, timeout=25).stdout
        j = json.loads(out)
        if j:
            r = (round(float(j[0]['lat']), 6), round(float(j[0]['lon']), 6), 'Nominatim')
    except Exception:
        r = None
    _nom[q] = r
    with open(NOMF, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'q': q, 'r': r}, ensure_ascii=False) + '\n')
    time.sleep(1.3)
    return r

def geo(addr):
    """回傳 (lat,lng,定位來源) 或 None。順序：OSM中心帶→門牌庫→Nominatim"""
    for fn in (geo_osm, geo_door, geo_nom):
        try:
            g = fn(addr)
        except Exception:
            g = None
        if g:
            return g
    return None

def in3k(lat, lng):
    d = dist(lat, lng)
    return (round(d) if d <= 3300 else None), d <= R

def parse_ping(s):
    t = N(s).strip()
    if re.fullmatch(r'\d+(?:\.\d+)?', t):
        return float(t)  # BFF area 欄為純數字（無「坪」字）
    m = re.search(r'(\d+(?:\.\d+)?)\s*坪', t)
    return float(m.group(1)) if m else None

def parse_wan(s):
    m = re.search(r'(\d[\d,]*)\s*萬', N(s))
    return int(m.group(1).replace(',', '')) if m else None

def save_json(obj, path):
    json.dump(obj, open(path, 'w', encoding='utf-8'), indent=1)

def park_class(txt):
    # 車位三類（Ed 12-02 口徑）：坡平｜機械｜平面但入口機械
    t = N(txt)
    if '坡道機械' in t or '坡機' in t:
        return '機械'
    if '坡道平面' in t or '坡平' in t:
        return '坡平'
    mech = any(w in t for w in ('機械', '塔位', '塔式', '單柱', '升降', '機械台', '倉儲'))
    flat = any(w in t for w in ('平面', '坡道', '自停'))
    if mech and flat:
        return '平面但入口機械'
    if mech:
        return '機械'
    if flat:
        return '坡平'
    return '未標'
