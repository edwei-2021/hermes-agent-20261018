# 任務3E：591 土地詳情頁（面積/類型/段/使用分區/lat-lng），重用 detail3c 快取增量補抓
import json, os, re, subprocess, time

B = os.path.expanduser('~/Task3/data/e3e')
C3 = os.path.expanduser('~/Task3/scripts/c3/detail3c.json')
CF = f'{B}/land_detail.json'
UA = 'Mozilla/5.0 (X11; Linux x64_64) AppleWebKit/537.36'
cand = json.load(open(B + '/land_cand.json'))
out = json.load(open(CF)) if os.path.exists(CF) else {}
cache = json.load(open(C3)) if os.path.exists(C3) else {}

def fetch(url):
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '-L', '--max-time', '20', url],
                           capture_output=True, text=True, timeout=25).stdout
    except Exception:
        return 'RETRY'
    if len(h) < 20000 or '頁面不存在' in h[:5000]:
        return None
    v = dict.fromkeys(('ping', 'ltype', 'duan', 'zone', 'll'))
    for m in re.finditer(r'"name":"([^"]{1,8})","value":"([^"]{1,60})"', h):
        k, val = m.group(1), m.group(2)
        if k == '土地面積':
            try: v['ping'] = float(val)
            except Exception: pass
        elif k == '土地類型': v['ltype'] = val
        elif k == '段名' and val: v['duan'] = val
        elif k == '地段' and val and not v['duan']: v['duan'] = val
        elif k == '使用分區': v['zone'] = val
    m = re.search(r'"latitude":\s*([0-9.]+)', h); n = re.search(r'"longitude":\s*([0-9.]+)', h)
    if m and n:
        la, lo = float(m.group(1)), float(n.group(1))
        if 22.0 < la < 23.6 and 119.6 < lo < 121.0:
            v['ll'] = [la, lo]
    return v

n = 0
for r in cand:
    u = r['url']
    if u in out: continue
    if u in cache and (cache[u] or {}).get('ll'):
        out[u] = cache[u]; continue
    v = fetch(u)
    if v == 'RETRY':
        time.sleep(2); v = fetch(u)
        if v == 'RETRY': v = None
    out[u] = v
    n += 1
    if n % 20 == 0:
        json.dump(out, open(CF, 'w'), ensure_ascii=False); print('fetched', n, flush=True)
    time.sleep(0.55)
json.dump(out, open(CF, 'w'), ensure_ascii=False)
ok = sum(1 for v in out.values() if v and v.get('ll'))
print('FINAL', len(out), 'with ll', ok)
