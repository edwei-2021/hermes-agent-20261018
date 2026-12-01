# 任務3A 權狀坪數修正（Ed 11-03：列表頁抓到的是使用坪數，必須用詳情頁 hid_area 權狀坪數）
import json, os, re, subprocess, time

D = os.path.expanduser
AF = D('~/.hermes/cache/scratch/tsmc5/area3a.json')
area = json.load(open(AF)) if os.path.exists(AF) else {}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'

urls = []
t = json.load(open(D('~/.hermes/cache/scratch/tsmc5/targets3a.json')))
for city, grp in t.items():
    for k in ('profit30', 'tsmc10'):
        urls += [x['url'] for x in grp.get(k, [])]
c = json.load(open(D('~/.hermes/cache/scratch/cy3a/targets_cy.json')))
for k in ('profit', 'inrange'):
    urls += [x['url'] for x in c.get(k, [])]

n = 0
for u in dict.fromkeys(urls):
    if u in area:
        continue
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', u],
                           capture_output=True, text=True, timeout=25).stdout
        m = re.search(r'id="hid_area" value="([0-9.]+)"', h)
        m2 = re.search(r'id="hid_mainarea" value="([0-9.]+)"', h)
        if m:
            a = float(m.group(1))
            area[u] = [a, float(m2.group(1)) if m2 else None] if 3 < a < 3000 else None
        else:
            area[u] = None
    except Exception:
        area[u] = None
    n += 1
    if n % 20 == 0:
        json.dump(area, open(AF, 'w'))
        print(f'{n} fetched, ok={sum(1 for v in area.values() if v)}', flush=True)
    time.sleep(0.6)
json.dump(area, open(AF, 'w'))
ok = [u for u in dict.fromkeys(urls) if area.get(u)]
print(f'AREA-DONE total={len(set(urls))} ok={len(ok)}')
for u in dict.fromkeys(urls):
    if not area.get(u):
        print('FAIL', u)
