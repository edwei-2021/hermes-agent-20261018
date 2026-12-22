import zipfile
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
# dump raw head of one a_build file fully
with z.open('a_lvr_land_a_build.csv') as f:
    for i in range(6):
        print(f'L{i}:', f.readline().decode('utf-8','replace').strip()[:150])
print('=== 搜尋 水田街 命中 ===')
for n in sorted(z.namelist()):
    if n.endswith('_build.csv') or ('_build' in n and n.endswith('.csv')):
        with z.open(n) as f:
            txt = f.read().decode('utf-8','replace')
        if '水田街' in txt:
            for line in txt.splitlines():
                if '水田街' in line:
                    print(n.split('_')[0], '|', line[:160])
                    break
