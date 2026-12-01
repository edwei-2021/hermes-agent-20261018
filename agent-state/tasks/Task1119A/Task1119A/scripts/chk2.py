import zipfile, csv, glob
z=glob.glob('/mnt/d/h-data/lvr-cache/season/115S3.zip')[0]
with zipfile.ZipFile(z) as zz:
    name=[n for n in zz.namelist() if n.endswith('j_lvr_land_b.csv')][0]
    with zz.open(name) as f:
        rd=csv.DictReader((l.decode('utf-8-sig',errors='replace') for l in f))
        print(rd.fieldnames)
        n=0
        for r in rd:
            if '寶山' in (r.get('地址') or ''):
                print(json.dumps(r,ensure_ascii=False) if False else r)
                n+=1
                if n>=3: break
