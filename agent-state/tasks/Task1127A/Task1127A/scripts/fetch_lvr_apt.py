# 1127A 實價登錄節：內政部實價登錄 season CSV（正典池 /mnt/d/h-data/lvr-cache/season/）
# 口徑：臺北市成屋買賣 × 建物型態=公寓 × 交易標的含建物 × 近一年 × 門牌定位後距中心≤1km
# 座標：t1127lib.geo()（門牌庫 door_taipei.db 優先，OSM 覆核備援）；編號＝內政部案號（Ed 永久識別號規則）
import sys, os, json, zipfile, csv, io, re, glob, datetime
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *  # CLAT CLNG dist geo D N in3k
from t1127lib import _twd97  # 底線名不在星號匯入內（近號插補要用）

SEASON_DIR = '/mnt/d/h-data/lvr-cache/season'

# 門牌庫＋同巷最近號插補（實價門牌常缺單號；邻近號差通常 <20m，優於 OSM 路段插值）
import sqlite3
_DI = None
def _di():
    global _DI
    if _DI is None:
        dmap, idx = door_idx()
        rng = {}
        con = sqlite3.connect('file:/mnt/d/h-data/geo/door_taipei.db?mode=ro', uri=True)
        for code, road, xiang, nong, hao, e, n in con.execute('select code,road,xiang,nong,hao,e,n from door'):
            b = N(hao).split('之')[0]
            if b.isdigit():
                rng.setdefault((code, N(road), xiang, nong), []).append((int(b), e, n))
        _DI = (dmap, idx, rng)
    return _DI

def geo_door2(addr):
    g = geo_door(addr)
    if g:
        return g
    dmap, idx, rng = _di()
    a = N(addr).replace(' ', '').replace('臺', '台')  # 12-09：同 geo_door 臺→台
    m = RE_ADDR.search(a)
    if not m or not m.group(3) or not m.group(8):
        return None
    dn, road, seg = m.group(2), m.group(3), m.group(5)
    xiang, nong, hao = m.group(6) or '', m.group(7) or '', m.group(8).split('之')[0]
    if not hao.isdigit():
        return None
    rd = road + (seg + '段' if seg else '')
    codes = [c for c, nm in dmap.items() if dn and dn == nm] or list(dmap)
    best = None
    for code in codes:
        for r_ in (rd, road):
            lst = rng.get((code, r_, xiang, nong))
            if not lst:
                continue
            d0 = min(lst, key=lambda t: abs(t[0] - int(hao)))
            gap = abs(d0[0] - int(hao))
            if best is None or gap < best[3]:
                best = (d0[0], d0[1], d0[2], gap)
            if gap <= 6:
                return _twd97(d0[1], d0[2]) + ('門牌庫近號',)
    if best and best[3] <= 20:
        return _twd97(best[1], best[2]) + ('門牌庫近號',)
    return None

TODAY = datetime.date.today()
CUTOFF = TODAY - datetime.timedelta(days=365)
CUTOFF_ROC = (CUTOFF.year - 1911) * 10000 + CUTOFF.month * 100 + CUTOFF.day

def roc_to_ce(s):
    s = str(s).strip()
    if len(s) != 7 or not s.isdigit():
        return s
    return f'{int(s[:3]) + 1911}/{s[3:5]}/{s[5:7]}'

seen, out = set(), []
miss = 0
for zf in sorted(glob.glob(SEASON_DIR + '/*.zip')):
    z = zipfile.ZipFile(zf)
    if 'a_lvr_land_a.csv' not in z.namelist():
        continue
    txt = z.read('a_lvr_land_a.csv').decode('utf-8-sig', errors='ignore')
    rd = csv.DictReader(io.StringIO(txt))
    for i, r in enumerate(rd):
        if i == 0:  # 第2列為英文對照列
            continue
        try:
            d = int(r.get('交易年月日') or 0)
        except ValueError:
            continue
        if d < CUTOFF_ROC:
            continue
        if not (r.get('建物型態') or '').startswith('公寓'):
            continue
        if '建物' not in (r.get('交易標的') or ''):
            continue
        cid = (r.get('編號') or '').strip()
        if not cid or cid in seen:
            continue
        seen.add(cid)
        addr = N(r.get('土地位置建物門牌') or '')
        # 實價門牌必以門牌庫為準（±3m，缺號用同巷近號±20m），OSM 僅備援；不用 Nominatim
        g = geo_door2(addr) or geo_osm(addr)
        if not g:
            miss += 1
            continue
        dm = dist(g[0], g[1])
        if dm > 1000:
            continue
        try:
            tot = round(int(r['總價元']) / 10000)
        except (ValueError, KeyError):
            tot = None
        try:
            up = round(float(r['單價元平方公尺']) * 3.30578 / 10000, 1)
        except (ValueError, KeyError):
            up = None
        rooms = '/'.join(x for x in (r.get('建物現況格局-房'), r.get('建物現況格局-廳'),
                                     r.get('建物現況格局-衛')) if x)
        out.append({'案號': cid, '日期': roc_to_ce(d), 'ROC日': d, '區': r.get('鄉鎮市區'),
                    '地址': addr, '樓層': N(r.get('移轉層次') or ''), '總樓層': r.get('總樓層數') or '',
                    '總價萬': tot, '每坪萬': up, '格局': rooms, '隔間': r.get('建物現況格局-隔間') or '',
                    '管理': r.get('有無管理組織') or '', '屋齡年': r.get('建築完成年月') or '',
                    '備註': r.get('備註') or '', '距離m': int(dm), '定位': g[2],
                    '緯度': round(g[0], 6), '經度': round(g[1], 6)})
out.sort(key=lambda x: -x['ROC日'])
save_json(out, D + 'lvr_apt_1k.json')
src = {}
for o in out:
    src[o['定位']] = src.get(o['定位'], 0) + 1
print('LVR 公寓買賣 1km 近一年:', len(out), '件｜定位失敗剔除', miss, '｜來源', src)
