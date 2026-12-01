# 抓土地詳情頁座標（僅限 ≤8.5km 候選區）
import json, os, re, subprocess, time

D = os.path.expanduser
S = D('~/.hermes/cache/scratch/tsmc5')
land = json.load(open(f'{S}/land.json'))
cand = {(c, d) for c, d, _ in json.load(open(f'{S}/land_cand.json'))}
pool = [r for r in land if (r['city'], r['district']) in cand]
CF = f'{S}/land_coords.json'
coords = json.load(open(CF)) if os.path.exists(CF) else {}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
done = 0
for r in pool:
    u = r['url']
    if u in coords: continue
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', u],
                           capture_output=True, text=True, timeout=25).stdout
        m = re.search(r'"latitude":\s*([0-9.]+)', h)
        n = re.search(r'"longitude":\s*([0-9.]+)', h)
        v = None
        if m and n:
            la, lo = float(m.group(1)), float(n.group(1))
            if 22.4 < la < 23.4 and 119.9 < lo < 120.6:
                v = [la, lo]
        coords[u] = v
    except Exception:
        coords[u] = None
    done += 1
    if done % 25 == 0:
        json.dump(coords, open(CF, 'w'))
        print(f'{done}/{len(pool)} ok={sum(1 for x in coords.values() if x)}', flush=True)
    time.sleep(0.5)
json.dump(coords, open(CF, 'w'))
print(f'DONE land {done}/{len(pool)} ok={sum(1 for x in coords.values() if x)}')
