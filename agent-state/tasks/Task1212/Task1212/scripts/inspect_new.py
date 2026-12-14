import zipfile, glob
# find the new-format zip once it's downloaded
fs = sorted(glob.glob('/mnt/d/h-data/lvr-cache/season_new/*.zip'))
print('new zips:', len(fs))
if not fs:
    print('尚未下載完成'); raise SystemExit
z = zipfile.ZipFile(fs[0])
n = z.namelist()
print('內檔數', len(n))
build = [x for x in n if 'build_final' in x]
print('build_final 檔數', len(build))
print('樣本名:', build[:3])
# 找 水田街 命中的城市代號
for x in build:
    with z.open(x) as f:
        hdr = f.readline().decode('utf-8','replace').strip()
        hit = None
        for line in f:
            l = line.decode('utf-8','replace')
            if '水田街' in l:
                hit = l.strip(); break
    if hit:
        print('★ 水田街 in', x.split('_')[0])
        print('  header:', hdr[:400])
        print('  row:', hit[:250])
