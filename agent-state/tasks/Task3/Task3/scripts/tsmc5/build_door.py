# 建 door.db：高雄115/06 + 台南114 門牌坐標 → sqlite（code,road,xiang,nong,hao,e,n）
import sqlite3, csv, re, sys, os
sys.path.insert(0, os.path.expanduser('~/.hermes/cache/scratch/tsmc5'))
from doorlib import norm, GEO, DB

FW = str.maketrans('０１２３４５６７８９', '0123456789')
def nnum(s): return (s or '').translate(FW).strip()

def strip_sfx(s, *sfx):
    for x in sfx:
        if s.endswith(x): s = s[:-len(x)]
    return s

con = sqlite3.connect(DB)
con.execute('DROP TABLE IF EXISTS door')
con.execute('CREATE TABLE door(code TEXT,road TEXT,xiang TEXT,nong TEXT,hao TEXT,e REAL,n REAL)')
con.execute('CREATE INDEX ix1 ON door(code,road,xiang,nong,hao)')
con.execute('CREATE INDEX ix2 ON door(code,road,xiang)')
con.execute('DROP TABLE IF EXISTS district')
con.execute('CREATE TABLE district(code TEXT PRIMARY KEY,name TEXT)')

# 行政區代碼對照
with open(f'{GEO}/kh_areocode.csv', encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        con.execute('INSERT OR IGNORE INTO district VALUES(?,?)', (r['鄉鎮市區代碼'], r['鄉鎮市區名稱'].replace('高雄市','').replace('臺','台')))
with open(f'{GEO}/tn_areocode.csv', encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        c8 = r['AreaCode']; c7 = '67' + f"{(int(c8)//10)%100*100:05d}"
        con.execute('INSERT OR IGNORE INTO district VALUES(?,?)', (c7, r['AreaName'].replace('台南市','').replace('臺','台')))
print('districts:', con.execute('SELECT COUNT(*) FROM district').fetchone()[0])

def load(path, code_col):
    ins = []
    with open(path, encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        e_col = next(c for c in cols if '橫' in c); n_col = next(c for c in cols if '縱' in c)
        for r in rd:
            code = r[code_col].strip()
            road = norm(r['街路段'])
            xiang = strip_sfx(nnum(r.get('巷','')), '巷')
            nong = strip_sfx(nnum(r.get('弄','')), '弄')
            hao = strip_sfx(nnum(re.sub(r'^第?','', r.get('號',''))), '號')
            try: e = float(r[e_col]); n = float(r[n_col])
            except Exception: continue
            ins.append((code, road, xiang, nong, hao, e, n))
            if len(ins) >= 50000:
                con.executemany('INSERT INTO door VALUES(?,?,?,?,?,?,?)', ins); ins.clear()
                print('...', path.split('_')[0], con.execute('SELECT COUNT(*) FROM door').fetchone()[0], flush=True)
    if ins: con.executemany('INSERT INTO door VALUES(?,?,?,?,?,?,?)', ins)

load(f'{GEO}/kh_doorplate.csv', '鄉鎮市區代碼')
load(f'{GEO}/tn_doorplate.csv', '地址-行政區域代碼')
con.commit()
print('TOTAL', con.execute('SELECT COUNT(*) FROM door').fetchone()[0])
