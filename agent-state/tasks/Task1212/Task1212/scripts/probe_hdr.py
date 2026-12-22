import zipfile, csv, io, collections
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
for nm in ('o_lvr_land_a.csv','o_lvr_land_c.csv'):
    with z.open(nm) as fh:
        f = io.TextIOWrapper(fh, encoding='utf-8', errors='replace')
        rd = csv.reader(f)
        hdr = next(rd)
        print('###', nm)
        print(hdr)
        cnt = collections.Counter()
        forms = collections.Counter()
        for r in rd:
            if '建物型態' in hdr:
                i = hdr.index('建物型態')
                if len(r) > i: forms[r[i]] += 1
        if forms:
            print('建物型態分布:', dict(forms.most_common(10)))
