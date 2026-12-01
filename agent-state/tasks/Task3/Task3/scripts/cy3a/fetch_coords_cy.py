# 抓 591 詳情頁內嵌座標（嘉義縣市全部售盤）→ coords_cy.json {houseid: [lat,lon]|None}
import json, os, re, subprocess, time, glob

D = os.path.expanduser
B = D('~/.hermes/cache/scratch/cy3a')
CF = f'{B}/coords_cy.json'
coords = json.load(open(CF)) if os.path.exists(CF) else {}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
items = []
for p in glob.glob(f'{B}/scan/*.jsonl'):
    for line in open(p, encoding='utf-8'):
        r = json.loads(line)
        items.append((str(r['houseid']), str(r.get('type') or '2')))
done = 0
for hid, typ in items:
    if hid in coords: continue
    u = f'https://sale.591.com.tw/home/house/detail/{typ}/{hid}.html'
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', u],
                           capture_output=True, text=True, timeout=25).stdout
        m = re.search(r'"latitude":\s*([0-9.]+)', h)
        n = re.search(r'"longitude":\s*([0-9.]+)', h)
        if m and n:
            la, lo = float(m.group(1)), float(n.group(1))
            coords[hid] = [la, lo] if (23 < la < 24 and 119.8 < lo < 121.0) else None
        else:
            coords[hid] = None
    except Exception:
        coords[hid] = None
    done += 1
    if done % 25 == 0:
        json.dump(coords, open(CF, 'w'))
        print(f'{done}/{len(items)} ok={sum(1 for v in coords.values() if v)}', flush=True)
    time.sleep(0.45)
json.dump(coords, open(CF, 'w'))
print(f'DONE fetched={done} ok={sum(1 for v in coords.values() if v)}')
