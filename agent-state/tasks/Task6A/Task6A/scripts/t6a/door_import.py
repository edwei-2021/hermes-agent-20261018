# 任務6A 前置：台北市門牌位置資料(data.taipei 115-11-02版) → 建立north专用 door_taipei.db
# 不動 door.db(高雄/台南)：台北行政區名與六都重名會破壞 DoorDB name→code 對應
# 區代碼對應＝以唯一地標道路實證推導（11-12 查證），非標準戶政排序
import csv, re, sqlite3, sys, time, unicodedata

SRC = '/mnt/d/h-data/geo/north/tpe_doorplate.csv'
DB = '/mnt/d/h-data/geo/door_taipei.db'
FW = str.maketrans('０１２３４５６７８９', '0123456789')
ROAD = re.compile(r'^(.{1,12}?(?:路|街|道))(第?[一二三四五六七八九十]+段)?$')
DISTS = {
    '63000010': '松山區', '63000020': '信義區', '63000030': '大安區', '63000040': '中山區',
    '63000050': '中正區', '63000060': '北投區', '63000070': '萬華區', '63000080': '文山區',
    '63000090': '南港區', '63000100': '內湖區', '63000110': '士林區', '63000120': '大同區',
}

def norm(s):
    s = (s or '').translate(FW)
    s = unicodedata.normalize('NFKC', s)
    return re.sub(r'\s+', '', s)

def main():
    con = sqlite3.connect(DB, timeout=120)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('PRAGMA synchronous=NORMAL')
    con.execute('CREATE TABLE IF NOT EXISTS district(code TEXT PRIMARY KEY, name TEXT)')
    con.execute('CREATE TABLE IF NOT EXISTS door(code TEXT, road TEXT, xiang TEXT, nong TEXT, hao TEXT, e REAL, n REAL)')
    con.executemany('INSERT OR REPLACE INTO district(code,name) VALUES(?,?)', DISTS.items())
    con.commit()
    n_in = n_skip = 0
    t0 = time.time()
    seen = set()
    batch = []
    with open(SRC, encoding='utf-8', newline='') as f:
        rd = csv.DictReader(f)
        for row in rd:
            code = norm(row['鄉鎮市區代碼'])
            if code not in DISTS:
                n_skip += 1
                continue
            m = ROAD.match(norm(row['街路段']))
            if not m:
                n_skip += 1
                continue
            road = m.group(1) + (m.group(2) or '')
            xiang = norm(row['巷']).replace('巷', '')
            nong = norm(row['弄']).replace('弄', '')
            mh = re.match(r'^(\d+(?:之\d+)?)號?', norm(row['號']))
            if not mh:
                n_skip += 1
                continue
            hao = mh.group(1)
            try:
                e = float(row['橫座標']); n = float(row['縱座標'])
            except Exception:
                n_skip += 1
                continue
            if not (250000 < e < 330000 and 2740000 < n < 2820000):
                n_skip += 1
                continue
            key = (code, road, xiang, nong, hao)
            if key in seen:
                continue
            seen.add(key)
            batch.append(key + (e, n))
            if len(batch) >= 20000:
                con.executemany('INSERT INTO door VALUES(?,?,?,?,?,?,?)', batch)
                con.commit()
                n_in += len(batch)
                batch.clear()
                print(f'{n_in} rows, {time.time()-t0:.0f}s', flush=True)
    if batch:
        con.executemany('INSERT INTO door VALUES(?,?,?,?,?,?,?)', batch)
        con.commit()
        n_in += len(batch)
    print('building indexes...', flush=True)
    con.execute('CREATE INDEX IF NOT EXISTS ix_door1 ON door(code,road,xiang,nong,hao)')
    con.execute('CREATE INDEX IF NOT EXISTS ix_door2 ON door(code,road)')
    con.commit()
    # QA：地標道路必須落在預期區
    QA = [('泰順街', '63000030'), ('愛國東路', '63000050'), ('松仁路', '63000020'),
          ('西昌街', '63000070'), ('景興路', '63000080'), ('吉利街', '63000120'),
          ('復興南路二段', '63000030'), ('辛亥路二段', '63000030')]
    ok = True
    for rk, want in QA:
        got = con.execute('SELECT code,COUNT(*) FROM door WHERE road=? GROUP BY code ORDER BY 2 DESC LIMIT 2', (rk,)).fetchall()
        hit = bool(got) and got[0][0] == want
        ok = ok and hit
        print('QA', rk, got, 'OK' if hit else 'FAIL')
    print(f'DONE imported={n_in} skipped={n_skip} qa={"PASS" if ok else "FAIL"} {time.time()-t0:.0f}s', flush=True)

if __name__ == '__main__':
    main()
