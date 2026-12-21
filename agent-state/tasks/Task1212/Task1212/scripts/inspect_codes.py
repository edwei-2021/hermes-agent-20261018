import zipfile
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
for n in sorted(z.namelist()):
    if n.endswith('_lvr_land_a_build.csv'):
        with z.open(n) as f:
            lines = [f.readline().decode('utf-8', 'replace').strip() for _ in range(6)]
        print(n.split('_')[0], '| L3:', lines[2][:24], '| L4:', lines[3][:24], '| L5:', lines[4][:30])
