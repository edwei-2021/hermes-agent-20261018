import zipfile, csv, io
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
code = None
for n in z.namelist():
    if n.endswith('_lvr_land_a_build.csv'):
        with z.open(n) as f:
            f.readline()
            r = f.readline().decode('utf-8', 'replace')
            if r.startswith('新竹市'):
                code = n.split('_')[0]; break
print('新竹市代號 =', code)
for kind, tag in (('a', 'sale'), ('c', 'rent')):
    n = f'{code}_lvr_land_{kind}_build.csv'
    with z.open(n) as f:
        txt = f.read().decode('utf-8', 'replace')
    rd = csv.reader(io.StringIO(txt))
    hdr = next(rd)
    row = next(rd)
    print(f'--- {tag} {n} 欄數={len(hdr)}')
    for i, (h, v) in enumerate(zip(hdr, row)):
        print(f'{i:02d} {h} = {v}')
