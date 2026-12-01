# 抓 591 詳情頁內嵌座標（Ed 10-31 標準：距離一律用物件實際座標）
import json, os, re, subprocess, time

D = os.path.expanduser
items = json.load(open(D('~/.hermes/cache/scratch/tsmc5/result.json')))['items']
CF = D('~/.hermes/cache/scratch/tsmc5/coords.json')
coords = json.load(open(CF)) if os.path.exists(CF) else {}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
done = 0
for it in items:
    u = it['url']
    if u in coords: continue
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', u],
                           capture_output=True, text=True, timeout=25).stdout
        m = re.search(r'"latitude":\s*([0-9.]+)', h)
        n = re.search(r'"longitude":\s*([0-9.]+)', h)
        if m and n:
            la, lo = float(m.group(1)), float(n.group(1))
            coords[u] = [la, lo] if (21 < la < 26 and 119 < lo < 123) else None
        else:
            coords[u] = None
    except Exception:
        coords[u] = None
    done += 1
    if done % 25 == 0:
        json.dump(coords, open(CF, 'w'))
        print(f'{done} fetched, ok={sum(1 for v in coords.values() if v)}', flush=True)
    time.sleep(0.5)
json.dump(coords, open(CF, 'w'))
print(f'DONE fetched={done} total_cached={len(coords)} ok={sum(1 for v in coords.values() if v)}')
