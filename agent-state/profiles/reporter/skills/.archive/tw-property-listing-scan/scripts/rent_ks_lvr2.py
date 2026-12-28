# 高雄市 lvr 租賃門牌級定位池：官方 season zips (112S4~115S3, e_lvr_land_c/_c_build) → DoorDB → geo_pool/ks_rent.pkl
# 正典副本（Task3/scripts/tsmc5 遺失時由此還原）。改城市：換字母＋行政區集合＋輸出檔名。
import zipfile, io, csv, os, re, sys, pickle, datetime as dt
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
sys.path.insert(0, os.path.expanduser('~/.hermes/cache/scratch/b3'))
from door_geo import DoorDB
from geonear import typ_of

SD = '/mnt/d/h-data/lvr-cache/season'
SEASONS = ['112S4', '113S1', '113S2', '113S3', '113S4', '114S1', '114S2', '114S3', '114S4', '115S1', '115S2', '115S3']
DISTRICTS = {'前鎮區', '苓雅區', '小港區', '鳳山區', '新興區', '前金區', '三民區', '旗津區', '大寮區'}
PSM = 3.3057855
FW = str.maketrans('０１２３４５６７８９', '0123456789')
t = dt.date.today()
def defroc(d): return int(f'{d.year-1911:03d}{d.month:02d}{d.day:02d}')
TODAY, WIN = defroc(t), defroc(t.replace(year=t.year - 3))

# 缺季時先抓：curl -sL -A "Mozilla/5.0" "https://plvr.land.moi.gov.tw/DownloadSeason?season=$q&type=zip&fileName=lvr_landcsv.zip" -o $SD/$q.zip
db = DoorDB()
rows = []
stat = {'skip': 0, 'miss': 0}
for s in SEASONS:
    zp = f'{SD}/{s}.zip'
    if not os.path.exists(zp): print(s, 'MISSING ZIP', flush=True); continue
    z = zipfile.ZipFile(zp)
    for n in z.namelist():
        b = os.path.basename(n)
        if b not in ('e_lvr_land_c.csv', 'e_lvr_land_c_build.csv'): continue  # e=高雄市（本 feed 字母表，新源必 dump 驗證）
        with z.open(n) as f:
            for r in csv.DictReader(io.TextIOWrapper(f, 'utf-8-sig')):
                if r.get('鄉鎮市區') not in DISTRICTS: continue
                d = (r.get('租賃年月日') or '').translate(FW)
                if not re.match(r'^\d{6,7}$', d): stat['skip'] += 1; continue
                ymd = int(d)
                if not (WIN <= ymd <= TODAY): stat['skip'] += 1; continue
                kind = (r.get('出租型態') or '').strip()
                bt = (r.get('建物型態') or '').split('(')[0].strip()
                if kind == '車位' or '車位' in bt: stat['skip'] += 1; continue
                try:
                    area = float(r.get('建物總面積平方公尺') or 0)
                    rent = float(r.get('總額元') or 0) - float(r.get('車位總額元') or 0)
                except ValueError: stat['skip'] += 1; continue
                if rent <= 0 or area <= 0: stat['skip'] += 1; continue
                ping = area / PSM
                if not (2 <= ping <= 150): stat['skip'] += 1; continue
                unit = rent / ping
                if not (300 <= unit <= 30000): stat['skip'] += 1; continue
                addr = (r.get('土地位置建物門牌') or '').strip()
                g = db.geo(addr)
                if not g: stat['miss'] += 1; continue
                rows.append({'lat': g[0], 'lng': g[1], 'lv': g[2], 'ymd': ymd, 'dist': r.get('鄉鎮市區'),
                             'addr': addr, 'ping': round(ping, 1), 'rent': int(rent), 'unit': int(unit),
                             'typ': typ_of(bt), 'bt': bt, 'kind': kind,
                             'rooms': r.get('建物現況格局-房') or ''})
    print(s, 'pool', len(rows), 'skip', stat['skip'], 'miss', stat['miss'], flush=True)  # 每季計數＝紅旗點：0 或暴增暴減先審
    pickle.dump(rows, open(os.path.expanduser('~/.hermes/cache/geo_pool/ks_rent_part.pkl'), 'wb'))
out = os.path.expanduser('~/.hermes/cache/geo_pool/ks_rent.pkl')
pickle.dump(rows, open(out, 'wb'))
lv = {}
for r in rows: lv[r['lv']] = lv.get(r['lv'], 0) + 1
print('DONE', len(rows), 'skip', stat['skip'], 'miss', stat['miss'], lv, out, flush=True)
