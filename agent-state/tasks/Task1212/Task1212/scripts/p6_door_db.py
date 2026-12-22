import csv, io, glob, json, re, math, unicodedata, sqlite3, statistics
import sys
sys.path.insert(0, '/home/kevin/Task3/scripts/tsmc5')
from doorlib import tm2_to_wgs, norm

DB = '/home/kevin/Task1212/data/hszcity_door.db'
con = sqlite3.connect(DB)
con.execute('DROP TABLE IF EXISTS door')
con.execute('CREATE TABLE door(addr TEXT PRIMARY KEY, lat REAL, lon REAL, dist TEXT)')
con.execute('CREATE INDEX idx_latlon ON door(lat, lon)')
FW = str.maketrans('０１２３４５６７８９', '0123456789')
n = 0
for f in glob.glob('/mnt/d/h-data/geo/hszcity_door_*.csv'):
    with open(f, encoding='utf-8-sig') as fh:
        rd = csv.DictReader(fh)
        for row in rd:
            addr = row['地址'].translate(FW)
            addr = unicodedata.normalize('NFKC', addr)
            addr = re.sub(r'\s+', '', addr)
            try:
                e, nn = float(row['橫座標']), float(row['縱座標'])
            except (ValueError, TypeError, KeyError):
                continue
            if not (200000 < e < 300000 and 2700000 < nn < 2800000):
                continue
            lat, lon = tm2_to_wgs(e, nn)
            d = {'1001801': '東區', '1001802': '北區', '1001803': '香山區'}.get(row['鄉鎮市區代碼'].strip('"'), '')
            con.execute('INSERT OR IGNORE INTO door VALUES(?,?,?,?)', (addr, lat, lon, d))
            n += 1
con.commit()
print('door rows:', n, 'distinct addr:', con.execute('SELECT COUNT(*) FROM door').fetchone()[0])
# center verify: 水田街206巷47號
for q in ['水田街206巷47號', '水田街206巷', '水田街']:
    r = con.execute("SELECT addr,lat,lon,dist FROM door WHERE addr LIKE ? LIMIT 5", ('%'+q+'%',)).fetchall()
    print(q, '->', r)
