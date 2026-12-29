#!/usr/bin/env python3
# 共同任務1117A：某路段有哪些巷子 + 每條巷子每個門牌座標
# 用法: road_lanes.py <路段名> [輸出目錄]
#   路段名不含「段」→ 涵蓋全部段（如 信義路 → 一段..六段）；含「段」→ 僅該段。
# 來源: 台北市門牌位置數值資料(民政局, data.taipei 每月更新, TWD97 TM2 121 EPSG:3826)
# 池: /mnt/d/h-data/geo/tpe_door_202611.csv（112萬筆; 使用先查 pool_registry 新鮮度）
# 輸出: <路段>-門牌明細-日期.csv + <路段>-門牌地圖-日期.kml（資料夾 區/段/巷）
import csv, re, sys, os, unicodedata, collections, datetime
from pyproj import Transformer  # 拒絕級數備援（教訓 2026-11-13）

CSV_SRC = '/mnt/d/h-data/geo/tpe_door_202611.csv'
DIST = {  # data.taipei CSV 內部區代碼→區名：以本資料路段反查驗證（1117A 2026-11-17 全12碼核畢）
    '63000010': '松山區', '63000020': '信義區', '63000030': '大安區', '63000040': '中山區',
    '63000050': '中正區', '63000060': '大同區', '63000070': '萬華區', '63000080': '文山區',
    '63000090': '南港區', '63000100': '內湖區', '63000110': '士林區', '63000120': '北投區'}

if len(sys.argv) < 2:
    sys.exit('用法: road_lanes.py <路段名> [輸出目錄]')
ROAD = re.sub(r'\s+', '', unicodedata.normalize('NFKC', sys.argv[1]))
OUTDIR = os.path.expanduser(sys.argv[2] if len(sys.argv) > 2 else '~/共同任務1117A')
os.makedirs(OUTDIR, exist_ok=True)
TODAY = datetime.date.today().isoformat()
if ROAD.endswith('段'):
    pat = re.compile('^' + re.escape(ROAD) + '$')
    label = ROAD
else:
    pat = re.compile('^' + re.escape(ROAD) + '([一二三四五六七八九十]+段)?$')
    label = ROAD

def nf(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', s or ''))

def lanek(l):
    m = re.match(r'(\d+)', l)
    return (1, 10 ** 9) if not m else (0, int(m.group(1)))
def haok(h):
    p = re.match(r'(\d+)(?:之(\d+))?', str(h))
    return (int(p.group(1)), int(p.group(2)) if p and p.group(2) else 0) if p else (10 ** 9, 0)

_tf = Transformer.from_crs('EPSG:3826', 'EPSG:4326', always_xy=True)
keys, coords = [], []
seen = set()
road_seen = collections.Counter()
with open(CSV_SRC, encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        road = nf(r['街路段'])
        if not pat.match(road):
            continue
        hao = nf(r['號'])
        m = re.match(r'^(\d+(?:之\d+)?)號', hao)
        if not m:
            continue
        key = (r['鄉鎮市區代碼'], road, nf(r['巷']), nf(r['弄']), m.group(1))
        if key in seen:
            continue
        seen.add(key)
        keys.append(key)
        coords.append((float(r['橫座標']), float(r['縱座標']), r['村里'].strip(), r['鄰'].strip()))
        road_seen[road] += 1
if not keys:
    sys.exit(f'無匹配路段: {ROAD}（確認段名，如 信義路三段）')

lons, lats = _tf.transform([c[0] for c in coords], [c[1] for c in coords])
duan_rank = lambda d: (0, re.search(r'([一二三四五六七八九十]+)段', d).group(1)) if d.endswith('段') else (0, '')
order = sorted(range(len(keys)), key=lambda i: (keys[i][0], keys[i][1], lanek(keys[i][3]), haok(keys[i][4])))

csv_path = f'{OUTDIR}/{label}-門牌明細-{TODAY}.csv'
with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['行政區', '路段', '巷', '弄', '門牌號', '緯度(WGS84)', '經度(WGS84)', 'TWD97-X', 'TWD97-Y', '村里', '鄰'])
    for i in order:
        dc, road, lane, lou, hao = keys[i]
        v = coords[i]
        w.writerow([DIST.get(dc, dc), road, lane or '（主路段）', lou or '', hao + '號',
                    f'{lats[i]:.7f}', f'{lons[i]:.7f}', f'{v[0]:.1f}', f'{v[1]:.1f}', v[2], v[3]])

cnt = collections.Counter((DIST.get(dc, dc), road, lane or '（主路段）') for dc, road, lane, _, _ in keys)
print('路段群', label, '門牌總數', len(keys), '路段構成', dict(road_seen))
for k in sorted(cnt, key=lambda x: (x[0], x[1], lanek('' if x[2] == '（主路段）' else x[2]))):
    print(' ', k[0], k[1], k[2], cnt[k])

def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace("'", '&apos;')
folders = collections.defaultdict(list)
for i in order:
    dc, road, lane, lou, hao = keys[i]
    folders[(DIST.get(dc, dc), road, lane or '（主路段）')].append(i)
plm, cur = [], None
for fk in sorted(folders, key=lambda x: (x[0], x[1], lanek('' if x[2] == '（主路段）' else x[2]))):
    if cur != fk[:2]:
        if cur:
            plm.append('</Folder>' * 2)
        plm.append(f'<Folder><name>{esc(fk[0])}</name><Folder><name>{esc(fk[1])}</name>')
        cur = fk[:2]
    plm.append(f'<Folder><name>{esc("巷:" + fk[2] if fk[2] != "（主路段）" else "主路段")}</name>')
    for i in folders[fk]:
        dc, road, lane, lou, hao = keys[i]
        addr = DIST.get(dc, dc) + road + (f'{lane}巷' if lane else '') + (f'{lou}弄' if lou else '') + f'{hao}號'
        plm.append(f'<Placemark><name>{esc((lou + "弄/" if lou else "") + str(hao) + "號")}</name>'
                   f'<description>{esc(addr + "｜" + coords[i][2] + coords[i][3] + "鄰")}</description>'
                   f'<Point><coordinates>{lons[i]:.7f},{lats[i]:.7f},0</coordinates></Point></Placemark>')
    plm.append('</Folder>')
if cur:
    plm.append('</Folder>' * 2)
kml_path = f'{OUTDIR}/{label}-門牌地圖-{TODAY}.kml'
open(kml_path, 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
    f'<name>{esc(label)} 全門牌座標（台北市門牌位置數值資料 2026-11-02 版）</name>' + ''.join(plm) + '</Document></kml>')
print('CSV', csv_path)
print('KML', kml_path)
