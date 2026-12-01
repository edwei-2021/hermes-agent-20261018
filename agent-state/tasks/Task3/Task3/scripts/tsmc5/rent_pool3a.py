# 任務3A 租盤池 v2：SSR 重試直到抓到卡 + 抓全區總筆數
import requests, re, json, time, os
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0'}
BASE = os.path.expanduser('~/Task3/data/tsmc5')
SM = json.load(open(f'{BASE}/rent_sec_map.json'))
OUT = f'{BASE}/rent_pool3a.json'
TOTF = f'{BASE}/rent_totals3a.json'
pool = json.load(open(OUT)) if os.path.exists(OUT) else {}
tot = json.load(open(TOTF)) if os.path.exists(TOTF) else {}

def parse(h):
    out = {}
    for m in re.finditer(r'href="https://rent\.591\.com\.tw/(\d{6,})"', h):
        cid = m.group(1)
        if cid in out: continue
        blk = h[max(0, m.start()-3000):m.start()+3000]
        t = re.sub(r'<[^>]+>', '|', blk)
        t = re.sub(r'&[a-z]+;', ' ', t)
        t = re.sub(r'\|+', '|', t)
        t = re.sub(r'\|{0,3}(?=元/月)', '', t)
        road = re.search(r'([一-龥]{1,4}區)-([^\|<]{1,28}?)(?=\|)', t)
        ping = re.search(r'(\d+(?:\.\d+)?)\s*坪', t)
        rent = re.search(r'([\d,]{3,})\s*[|<>a-z/"=]*元/月', t)
        lay = re.search(r'\d+房|套房|雅房|隔間套房', t)
        if not rent: continue
        out[cid] = {'road': (road.group(2).strip() if road else ''),
                    'ping': float(ping.group(1)) if ping else None,
                    'rent': int(rent.group(1).replace(',', '')),
                    'lay': lay.group(0) if lay else '', 'txt': t[:150]}
    return out

def get(url):
    for a in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=25)
            return r.text
        except Exception:
            time.sleep(2 + a * 2)
    return ''

for city in os.environ.get('RENT_CITIES', '台南市,高雄市').split(','):
    rid = 15 if city == '台南市' else 17
    p = pool.setdefault(city, {})
    for sid, dist in sorted(SM[city].items(), key=lambda x: int(x[0])):
        d = p.setdefault(dist, {})
        u0 = f'https://rent.591.com.tw/list?region={rid}&section={sid}&firstRow=0&page=1'
        h = get(u0)
        m = re.search(r'共<[^>]*>\s*([\d,]+)|共\s*([\d,]+)\s*筆', h)
        if m: tot[dist] = int((m.group(1) or m.group(2)).replace(',', ''))
        got = parse(h)
        for a in range(3):
            if len(got) >= 25: break
            h2 = get(u0 + '&t=' + str(int(time.time())))
            got.update(parse(h2))
            time.sleep(1)
        d.update(got)
        pg = 2
        while pg <= 30 and len(got) >= 25:
            h = get(f'https://rent.591.com.tw/list?region={rid}&section={sid}&firstRow=0&page={pg}')
            got = parse(h)
            if len(got) < 10: break
            d.update(got)
            pg += 1
            time.sleep(0.3)
        print(city, dist, len(d), tot.get(dist, '?'), flush=True)
        json.dump(pool, open(OUT + '.tmp', 'w'), ensure_ascii=False); os.replace(OUT + '.tmp', OUT)
        json.dump(tot, open(TOTF, 'w'), ensure_ascii=False)
print('RENTPOOL2 DONE', {c: sum(len(v) for v in pool[c].values()) for c in pool})
