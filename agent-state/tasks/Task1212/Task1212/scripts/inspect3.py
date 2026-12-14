import zipfile
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
# 主表 a_lvr_land_a.csv：先 dumped header
with z.open('a_lvr_land_a.csv') as f:
    for i in range(3):
        print(f'H{i}:', f.readline().decode('utf-8','replace').strip()[:300])
print('=== 水田街 命中（主表）===')
for code in 'abcefghijklmnopqtuvwxyz':
    n = f'{code}_lvr_land_a.csv'
    try:
        with z.open(n) as f:
            txt = f.read().decode('utf-8','replace')
    except KeyError:
        continue
    hits = [l for l in txt.splitlines() if '水田街' in l]
    if hits:
        print(f'[{code}] {len(hits)} 筆')
        for h in hits[:4]:
            print('   ', h[:180])
