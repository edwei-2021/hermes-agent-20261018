# 門牌級 geocoding：內政部六都門牌坐標(TWD97 TM2 121) → WGS84，sqlite 索引
# 資料來源: 高雄市115年門牌坐標(data.kcg 6月), 台南市114年門牌坐標(data.tainan)
import math, re, sqlite3, os, unicodedata

GEO = os.path.expanduser('/mnt/d/h-data/geo')
DB = f'{GEO}/door.db'

# ---- TWD97 TM2 (EPSG:3880) 反投影 → 经纬度; TWD97≈WGS84(差<1m)，忽略基准偏移 ----
_A = 6378137.0; _F = 1/298.257223563
_E2 = _F*(2-_F); _EP2 = _E2/(1-_E2)
_K0 = 0.9999; _LAM0 = math.radians(121.0); _FE = 250000.0; _FN = 0.0
_E1 = (1-math.sqrt(1-_E2))/(1+math.sqrt(1-_E2))

def tm2_to_wgs(e, n):
    mu = n/(_A*_K0)
    e1, e1_2 = _E1, _E1*_E1
    phi1 = (mu + (2*e1 - 2/3*e1_2)*math.sin(2*mu) + (5/3*e1_2 - 5/3*e1**3)*math.sin(4*mu)
            + (104/45*e1**3)*math.sin(6*mu))
    _C1 = _EP2*math.cos(phi1)**2
    _T1 = math.tan(phi1)**2
    _R1 = _A*(1-_E2)/(1-_E2*math.sin(phi1)**2)**1.5
    _D = (e-_FE)/(_R1*_K0)
    _N1 = _A/(1-_E2*math.sin(phi1)**2)**0.5
    lat = phi1 - (_N1*math.tan(phi1)/_R1)*(_D**2/2 - (5+3*_T1+10*_C1-9*_EP2)*_D**4/24
          + (61+90*_T1+45*_T1**2)*_D**6/720)
    lon = _LAM0 + (_D - (1+2*_T1+_C1)*_D**3/6 + (5-2*_C1+28*_T1-3*_EP2+24*_T1**2)*_D**5/120)/math.cos(phi1)
    return round(math.degrees(lat), 7), round(math.degrees(lon), 7)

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
            if row: return tm2_to_wgs(row[0], row[1]) + ('門牌',)
            # 號找不到→取該巷弄/道路
        if xiang:
            row = self.con.execute('SELECT AVG(e),AVG(n),COUNT(*) FROM door WHERE code=? AND road=? AND xiang=?',
                                   (code, rk, xiang)).fetchone()
            if row and row[2] >= 2: return tm2_to_wgs(row[0], row[1]) + ('巷弄',)
        # 2) 道路級：長路用號數插值不可行，取道路點群的中位點；先嘗試帶段、再退無段
        for r2 in ([rk] + ([road] if duan else [])):
            cnt = self.con.execute('SELECT COUNT(*) FROM door WHERE code=? AND road=?', (code, r2)).fetchone()[0]
            if cnt >= 1:
                pts = self.con.execute('SELECT e,n FROM door WHERE code=? AND road=?', (code, r2)).fetchall()
                es = sorted(p[0] for p in pts); ns = sorted(p[1] for p in pts)
                return tm2_to_wgs(es[len(es)//2], ns[len(ns)//2]) + ('道路',)
        return None
