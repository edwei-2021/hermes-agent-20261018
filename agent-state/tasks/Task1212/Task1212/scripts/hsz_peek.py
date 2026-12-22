import csv, io
p = '/mnt/d/h-data/geo/hsz_door_1131225.csv'
raw = open(p, 'rb').read(4000)
for enc in ('utf-8-sig', 'big5', 'cp950', 'utf-8'):
    try:
        txt = raw.decode(enc)
        print('enc=', enc); break
    except Exception:
        continue
rows = list(csv.reader(io.StringIO(txt)))
print('cols:', rows[0][:40])
for r in rows[1:4]:
    print(r[:40])
