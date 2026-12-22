import zipfile, re, json, csv, io, os, unicodedata, collections
SEASONS = ['112S3','113S1','113S2','113S3','114S1','114S2','114S3','115S1','115S2','115S3']
DIR = '/mnt/d/h-data/lvr-cache/season'
CUT = (2023, 12, 12)
def fnum(s):
    s = unicodedata.normalize('NFKC', (s or '').strip())
    try: return float(s)
    except Exception: return 0.0
cnt = collections.Counter(); samples = collections.defaultdict(list)
MIN_M2 = 15 * 3.305785
for s in SEASONS:
    zp = f'{DIR}/{s}.zip'
    if not os.path.exists(zp): continue
    z = zipfile.ZipFile(zp)
    for nm in z.namelist():
        if not (nm.startswith('o_') and nm.endswith('_land_a.csv')): continue
        with z.open(nm) as fh:
            rd = csv.reader(io.TextIOWrapper(fh, encoding='utf-8', errors='replace'))
            try: hdr = [h.lstrip('\ufeff') for h in next(rd)]
            except StopIteration: continue
            if '建物門牌' not in hdr and '土地位置建物門牌' not in hdr: continue
            col = {h: i for i, h in enumerate(hdr)}
            ac = col.get('建物門牌', col.get('土地位置建物門牌'))
            for r in rd:
                if len(r) <= ac: continue
                form = (r[col['建物型態']] if len(r) > col['建物型態'] else '')
                if not form.startswith('公寓'): continue
                dt = re.match(r'(\d{3})(\d{2})(\d{2})', unicodedata.normalize('NFKC', r[col['交易年月日']]))
                if not dt: continue
                y = int(dt.group(1)) + 1911
                if (y, int(dt.group(2)), int(dt.group(3))) < CUT: continue
                if fnum(r[col['建物移轉總面積平方公尺']]) < MIN_M2: continue
                addr = r[ac].strip()
                if not addr.startswith('新竹市'): continue
                if re.search(r'段.*?地號', addr):
                    cnt['段地號式'] += 1
                    if len(samples['段地號式']) < 8: samples['段地號式'].append(addr)
                else:
                    cnt['路段式'] += 1
                    if len(samples['路段式']) < 5: samples['路段式'].append(addr)
print('15年內 公寓 ≥15坪（全新竹市）:', dict(cnt))
for k, v in samples.items():
    print(k, 'samples:'); [print('  ', a) for a in v]
