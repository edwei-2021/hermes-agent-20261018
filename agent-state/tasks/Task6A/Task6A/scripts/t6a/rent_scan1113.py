# 任務6A 步驟2：台北市 591 租屋全掃（SSR；kind 不限＝整層住家+獨立套房+分租套房；分頁逐頁）
import json, os, re, time, requests

OUT = os.path.expanduser('~/Task6A/data/t6a')
os.makedirs(OUT, exist_ok=True)
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'}
TYPES = ('整層住家', '獨立套房', '分租套房', '雅房', '共生公寓')

def parse(page_html):
    out = []
    chunks = page_html.split('<div class="item" data-id="')[1:]
    for c in chunks:
        mid = re.match(r'(\d+)', c)
        if not mid: continue
        hid = mid.group(1)
        malt = re.search(r'alt="([^"]+)"', c)
        alt = malt.group(1) if malt else ''
        info = re.sub(r'<[^>]+>', '|', c[:4000])
        info = re.sub(r'\|+', '|', re.sub(r'\s+', ' ', info))
        rent = re.search(r'月租([\d,]+)元/月', alt)
        sec = re.search(r'([\u4e00-\u9fff]{1,3}區)-([^\s"]+?)\s*591租屋', alt)
        typ = next((t for t in TYPES if t in alt), '')
        lay = re.search(r'(\d+房\d+廳)', info)
        ping = re.search(r'([\d.]+)\s*坪', info)
        flr = re.search(r'(\d+)\s*F\s*/\s*(\d+)\s*F', info) or re.search(r'(\d+)\s*樓\s*/\s*(\d+)\s*樓', info)
        out.append({
            'id': hid, 'type': typ,
            'sec_addr': (sec.group(1) + sec.group(2)) if sec else '',
            'addr_raw': sec.group(2) if sec else '',
            'rent': int(rent.group(1).replace(',', '')) if rent else None,
            'layout': lay.group(1) if lay else '',
            'ping': float(ping.group(1)) if ping else None,
            'floor': flr.group(1) if flr else '',
            'floor_total': flr.group(2) if (flr and flr.group(2)) else '',
            'elevator': '有電梯' in info,
            'carport': '含車位' in info or '車位' in info[:2500],
            'title': alt.split(' 591租屋')[0][:60],
        })
    return out

def scan():
    path = f'{OUT}/台北市_rent_6A1113.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try: done.add(json.loads(ln)['id'])
            except Exception: pass
    f = open(path, 'a', buffering=1)
    for kind in (1, 2, 3):  # 1=整層住家 2=獨立套房 3=分租套房
        maxp, miss = None, 0
        page = 1
        while maxp is None or page <= maxp:
            url = f'https://rent.591.com.tw/list?region=1&kind={kind}&page={page}'
            t = None
            for attempt in range(4):
                try:
                    r = requests.get(url, headers=H, timeout=30)
                    if r.status_code == 200 and len(r.text) > 50000:
                        t = r.text; break
                except Exception: pass
                time.sleep(3 + attempt * 3)
            if t is None:
                print(f'kind {kind} page {page} GIVEUP', flush=True); break
            if maxp is None:
                pages = [int(x) for x in re.findall(r'page=(\d+)', t) if int(x) < 5000]
                maxp = max(pages) if pages else 1
                print(f'kind={kind} max_page={maxp}', flush=True)
            cards = parse(t)
            new = 0
            for c in cards:
                if c['id'] in done: continue
                done.add(c['id']); new += 1
                c['kind'] = kind
                f.write(json.dumps(c, ensure_ascii=False) + '\n')
            miss = 0 if new else miss + 1
            if page % 40 == 1 or miss:
                print(f'kind {kind} page {page}/{maxp} cards={len(cards)} new={new} total={len(done)}', flush=True)
            if miss >= 3:
                print(f'kind {kind}: 3 consecutive no-new pages — stop', flush=True); break
            page += 1
            time.sleep(0.8)
    print('RENT_SCAN_DONE', len(done), flush=True)

if __name__ == '__main__':
    scan()
