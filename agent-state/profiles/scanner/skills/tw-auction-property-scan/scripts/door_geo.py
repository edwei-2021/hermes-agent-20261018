# 門牌級 geocoding：內政部六都門牌坐標(TWD97 TM2 121) → 经纬度; sqlite 索引
# 資料來源: 高雄市115年門牌坐標(data.kcg 6月), 台南市114年門牌坐標(data.tainan)
# 資料庫: /mnt/d/h-data/geo/door.db（280MB 持久檔，不在本 skill 內；重建見 tw-property-listing-scan references/doorplate-geocoding.md）
import math, re, sqlite3, os, unicodedata

GEO = os.path.expanduser('/mnt/d/h-data/geo')
DB = f'{GEO}/door.db'

# ---- TWD97 TM2 (EPSG:3880) 反投影 → 经纬度; TWD97≈WGS84(差<1m)，忽略基准偏移 ----
_A = 6378137.0; _F = 1/298.257223563
_E2 = _F*(2-_F); _EP2 = _E2/(1-_E2)
_K0 = 0.9999; _LAM0 = math.radians(121.0); _FE = 250000.0; _FN = 0.0
_E1 = (1-math.sqrt(1-_E2))/(1+math.sqrt(1-_E2))

try:  # 優先用 PROJ 官方換算（若環境有 pyproj）
    from pyproj import Transformer as _Transformer, CRS as _CRS
    _tm2 = _CRS.from_proj4('+proj=tmerc +lat_0=0 +lon_0=121 +k=0.9999 '
                           '+x_0=250000 +y_0=0 +ellps=WGS84 +units=m +no_defs')
    _T2W = _Transformer.from_crs(_tm2, 'EPSG:4326', always_xy=True)
except Exception:
    _T2W = None

def _tm2_to_wgs_series(e, n):
    # Snyder p.44 反算（2026-11-13 重寫：舊版 mu 分母與 phi1 係數皆誤，偏南~600m）
    M = n / _K0
    mu = M / (_A * (1 - _E2/4 - 3*_E2**2/64 - 5*_E2**3/256))
    e1 = _E1
    phi1 = (mu + (3/2*e1 - 27/32*e1**3)*math.sin(2*mu)
            + (21/16*e1**2 - 55/32*e1**4)*math.sin(4*mu)
            + (151/96*e1**3)*math.sin(6*mu))
    _C1 = _EP2*math.cos(phi1)**2
    _T1 = math.tan(phi1)**2
    _R1 = _A*(1-_E2)/(1-_E2*math.sin(phi1)**2)**1.5
    _D = (e-_FE)/(_R1*_K0)
    _N1 = _A/(1-_E2*math.sin(phi1)**2)**0.5
    lat = phi1 - (_N1*math.tan(phi1)/_R1)*(_D**2/2 - (5+3*_T1+10*_C1-9*_EP2)*_D**4/24
          + (61+90*_T1+45*_T1**2)*_D**6/720)
    lon = _LAM0 + (_D - (1+2*_T1+_C1)*_D**3/6 + (5-2*_C1+28*_T1-3*_EP2+24*_T1**2)*_D**5/120)/math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)

def tm2_to_wgs(e, n):
    if _T2W is None:
        # 寧可硬失敗，也不用有系統性偏差的級數備援（教訓 2026-11-13：舊備援偏南 600m 潛伏數月）
        raise RuntimeError('pyproj 不可用：拒絕以有偏差的級數換算座標。請 pip install pyproj')
    lon, lat = _T2W.transform(e, n)
    return round(lat, 7), round(lon, 7)

# ---- 地址正規化 ----
_FW = str.maketrans('０１２３４５６７８９「」', '0123456789""')
def norm(s):
    s = (s or '').translate(_FW)
    s = unicodedata.normalize('NFKC', s)
    s = re.sub(r'\s+', '', s)
    return s

_ADDR = re.compile(
    r'^[㐀-鿿]{2,4}市([㐀-鿿]{1,4}[區鄉鎮])'
    r'([㐀-鿿]{1,10}?(?:路|街|道))'
    r'(第?[\d一二三四五六七八九十]+段)?'
    r'(?:([\d一二三四五六七八九十]+)巷)?'
    r'(?:([\d一二三四五六七八九十]+)弄)?'
    r'(?:([\d]+(?:之[\d]+)?)之?號)?')
def parse_addr(addr):
    """回傳 (district, road, duan, xiang, nong, hao) 或 None"""
    m = _ADDR.match(norm(addr))
    if not m: return None
    d, road, duan, xiang, nong, hao = m.groups()
    return d, road, duan or '', xiang or '', nong or '', hao or ''

def road_key(road, duan):
    return road + (duan if duan else '')

class DoorDB:
    def __init__(self, db=DB):
        self.con = sqlite3.connect(db)
        self.con.execute('PRAGMA journal_mode=WAL')
        self._districts()
        self._cache = {}
    def _districts(self):
        self.dist_code = {}
        for code, name in self.con.execute('SELECT code,name FROM district'):
            self.dist_code[name] = code
    def geo(self, addr, city=None):
        """→ (lat, lon, level) or None; level ∈ 門牌/巷弄/道路"""
        p = parse_addr(addr)
        if not p: return None
        d, road, duan, xiang, nong, hao = p
        code = self.dist_code.get(d)
        if not code: return None
        rk = road_key(road, duan)
        # 1) 門牌級精確
        if hao:
            row = self.con.execute('SELECT e,n FROM door WHERE code=? AND road=? AND xiang=? AND nong=? AND hao=?',
                                   (code, rk, xiang, nong, hao)).fetchone()
            if not row and xiang and not nong:  # 有些資料把弄併入號
                row = self.con.execute('SELECT e,n FROM door WHERE code=? AND road=? AND xiang=? AND hao=?',
                                       (code, rk, xiang, hao)).fetchone()
            if not row:  # 樓層級門牌：DB hao 存「26號四樓」黏合字串 → 前綴比對「26號%」
                row = self.con.execute("SELECT e,n FROM door WHERE code=? AND road=? AND xiang=? AND nong=? AND hao LIKE ?",
                                       (code, rk, xiang, nong, hao + '號%')).fetchone()
            if row: return tm2_to_wgs(row[0], row[1]) + ('門牌',)
            # 號找不到→取該巷弄/道路
        if xiang:
            row = self.con.execute('SELECT AVG(e),AVG(n),COUNT(*) FROM door WHERE code=? AND road=? AND xiang=?',
                                   (code, rk, xiang)).fetchone()
            if row and row[2] >= 2: return tm2_to_wgs(row[0], row[1]) + ('巷弄',)
        # 2) 道路級：取道路點群的中位點；先嘗試帶段、再退無段
        for r2 in ([rk] + ([road] if duan else [])):
            cnt = self.con.execute('SELECT COUNT(*) FROM door WHERE code=? AND road=?', (code, r2)).fetchone()[0]
            if cnt >= 1:
                pts = self.con.execute('SELECT e,n FROM door WHERE code=? AND road=?', (code, r2)).fetchall()
                es = sorted(p[0] for p in pts); ns = sorted(p[1] for p in pts)
                return tm2_to_wgs(es[len(es)//2], ns[len(ns)//2]) + ('道路',)
        return None
