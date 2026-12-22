"""12-14 收尾：信義兩支 re-ingest 快照（已在上一腳本完成入庫）＋跑 match 掛 property＋驗證。"""
import sqlite3
import sys

import os
sys.path.insert(0, os.path.expanduser('~/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts'))
from housedb import db, match

c = sqlite3.connect('/mnt/d/h-data/housedb/houses.db', timeout=90)
c.execute('PRAGMA busy_timeout=90000')
print('ingest 後 listing:', c.execute(
    "SELECT source, source_id, property_id, duplicated FROM listing "
    "WHERE source_id IN ('5152MB','1906UZ')").fetchall())
c.close()

conn = db.connect('/mnt/d/h-data/housedb/houses.db', data_dir='/mnt/d/h-data/housedb')
r = match.run(conn, db.load_listings(conn))
print('match:', {k: v for k, v in r.items() if isinstance(v, int)})
for row in conn.execute(
        "SELECT l.source_id, p.id, p.road, p.tier FROM listing l "
        "JOIN property p ON p.id=l.property_id "
        "WHERE l.source_id IN ('5152MB','1906UZ')").fetchall():
    print('掛到:', row)
