import zipfile
z = zipfile.ZipFile('/mnt/d/h-data/lvr-cache/season/115S3.zip')
n = z.namelist()
print('總檔數', len(n))
print(n[:10])
cand = [x for x in n if 'build' in x][:6]
print('build 檔名樣本:', cand)
if cand:
    with z.open(cand[0]) as f:
        f.readline()
        print('首列:', f.readline().decode('utf-8','replace')[:120])
