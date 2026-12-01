# 591 租屋池嘉義市/縣（region=12/13 分頁 SSR）→ rent_pool_cy.json {區:{id:{road,ping,rent,lay,txt}}}
import re, json, time, os, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36'}
P = os.path.expanduser('~/.hermes/cache/scratch/cy3a/rent_pool_cy.json')
pool = json.load(open(P)) if os.path.exists(P) else {}
REGIONS = [('嘉義市', 12), ('嘉義縣', 13)]

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'ignore')

def parse(h):
    out = {}
    for m in re.finditer(r'href="https://rent\.591\.com\.tw/(\d{6,})"', h):
        cid = m.group(1)
        if cid in out: continue
        blk = h[max(0, m.start() - 3000):m.start() + 3000]
        t = re.sub(r'<[^>]+>', '|', blk)
        t = re.sub(r'&[a-z]+;', ' ', t)
        t = re.sub(r'\|+', '|', t)
        road = re.search(r'([一-龥]{1,4}[市鄉區])-([^\|<]{1,28}?)(?=\|)', t)
        ping = re.search(r'(\d+(?:\.\d+)?)\s*坪', t)
        rent = re.search(r'([\d,]{3,})\s*</?[^|]*?>?\|?元/月', t) or re.search(r'([\d,]{3,})\|元/月', t) or re.search(r'([\d,]{3,})元/月', t)
        lay = re.search(r'\d+房|套房|雅房|隔間套房', t)
        if not rent: continue
        out[cid] = {'road': (road.group(2).strip() if road else ''),
                    'fullroad': (road.group(1) + '-' + road.group(2).strip() if road else ''),
                    'ping': float(ping.group(1)) if ping else None,
                    'rent': int(rent.group(1).replace(',', '')),
                    'lay': lay.group(0) if lay else '',
                    'txt': t[:180]}
    return out

for rname, rid in REGIONS:
    for pg in range(1, 21):
        try:
            h = fetch(f'https://rent.591.com.tw/list?region={rid}&page={pg}')
        except Exception as e:
            print(rname, pg, 'ERR', str(e)[:60], flush=True); break
        cards = parse(h)
        new = 0
        for cid, c in cards.items():
            dist = (c['fullroad'].split('-')[0] if c['fullroad'] else rname)
            d = pool.setdefault(dist, {})
            if cid not in d:
                d[cid] = c; new += 1
        print(rname, pg, 'cards', len(cards), 'new', new, flush=True)
        if not cards or new == 0 and pg > 2: break
        time.sleep(0.8)
json.dump(pool, open(P, 'w'), ensure_ascii=False)
tot = sum(len(v) for v in pool.values())
print('POOL TOTAL', tot, flush=True)
