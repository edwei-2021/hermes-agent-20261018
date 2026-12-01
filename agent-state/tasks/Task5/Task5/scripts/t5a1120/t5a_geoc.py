# 任務5A 步驟4.5：pin 誠實性覆核（Ed 11-09 珠海路假 pin 教訓）
# 對 final.json 全件：地址→Nominatim(主)/Photon(備援) 定位，與 591 pin 算距離
# 輸出 geoc.jsonl 逐件留帳：{'id','ok','addr_geo':[lat,lng],'d_m':距pin公尺,'src'}
import json, math, os, subprocess, time, urllib.parse

B = os.path.expanduser('~/Task5/data/t5a1120')
items = json.load(open(B + '/final.json'))
done = {}
fp = B + '/geoc.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln); done[r['id']] = r
        except Exception: pass

def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 6371000 * 2 * math.asin(math.sqrt(h))

def nom(addr):
    q = urllib.parse.quote(addr)
    out = subprocess.run(['curl', '-s', '--max-time', '20', '-A', 'hermes-research/1.0',
                          f'https://nominatim.openstreetmap.org/search?q={q}&format=json&limit=1&accept-language=zh-TW&countrycodes=tw'],
                         capture_output=True, text=True).stdout
    try:
        j = json.loads(out)
        if j:
            return [float(j[0]['lat']), float(j[0]['lon'])]
    except Exception: pass
    return None

def photon(addr):
    q = urllib.parse.quote(addr)
    out = subprocess.run(['curl', '-s', '--max-time', '20',
                          f'https://photon.komoot.io/api/?q={q}&limit=1&lang=zh-TW'],
                         capture_output=True, text=True).stdout
    try:
        j = json.loads(out)
        f = (j.get('features') or [None])[0]
        if f:
            return [f['center'][1], f['center'][0]]
    except Exception: pass
    return None

with open(fp, 'a', encoding='utf-8') as f:
    n = 0
    for x in items:
        cid = x['id']
        if cid in done:
            continue
        addr = x['addr'] or ''
        if not addr.startswith('台北市'):
            addr = '台北市' + addr
        time.sleep(1.25)
        g = nom(addr)
        src = 'nom'
        if not g:
            time.sleep(1.25)
            g = photon(addr)
            src = 'photon'
        if not g:
            time.sleep(1.25)
            g = nom(addr.replace('巷', '巷'))  # 再試一次（瞬時限流）
            src = 'nom2'
        rec = {'id': cid, 'ok': bool(g), 'addr_geo': g, 'src': src or 'none',
               'd_m': round(haversine(x['latlng'], g)) if g else None, 'addr': addr}
        f.write(json.dumps(rec, ensure_ascii=False) + '\n'); f.flush()
        done[cid] = rec
        n += 1
        if n % 20 == 0:
            bad = sum(1 for r in done.values() if r.get('d_m') and r['d_m'] > 2000)
            print(f'{n} done | 覆核過 {len(done)} | 位移>2km: {bad}', flush=True)
bad = [(r['id'], r['d_m']) for r in done.values() if r.get('d_m') and r['d_m'] > 2000]
nofind = [r['id'] for r in done.values() if not r.get('ok')]
print(f'ALL 覆核 {len(done)} | 位移>2km {len(bad)} | 定位不到 {len(nofind)}')
print('位移件:', bad[:40])
print('找不到:', nofind[:40])
