import collections, importlib.util
codes = collections.Counter()
hit = []
with open('/mnt/d/h-data/geo/hsz_door_1131225.csv', encoding='big5', errors='replace') as f:
    import csv
    rd = csv.reader(f)
    hdr = next(rd)
    for r in rd:
        if len(r) < 11: continue
        codes[r[0] + '/' + r[1]] += 1
        if '水田' in r[4]:
            hit.append(r)
print('縣市代碼:', dict(list(codes.items())[:10]), '…共', len(codes), '個代碼')
print('水田 命中:', len(hit))
for h in hit[:6]:
    print(h)
print('pyproj:', importlib.util.find_spec('pyproj') is not None)
