# 任務3 土地 591 land.591 列表全量掃描（curl 正典：SSR 卡片，page=N 有效，無 firstRow 坑）2026-11-04
# 產出 ~/Task3/data/scan_land_1104/<市>.jsonl：id,title,price(萬),ping(列表坪),ltype(農地/建地..),urban,loc,dist,tags,pin,unit(重算)
import requests, re, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
OUT = os.path.expanduser('~/Task3/data/scan_land_1104')
os.makedirs(OUT, exist_ok=True)
CITY = {'台南市': 15, '高雄市': 17}
BASE = 'https://land.591.com.tw/list?region={rid}&kind=11&type=2&page={pg}'

TITLE_RE = re.compile(r'<a class="link v-middle" href="https://land\.591\.com\.tw/sale/(\d+)"[^>]*title="([^"]*)"')

def parse(html):
    hits = [(m.start(), m.group(1), m.group(2)) for m in TITLE_RE.finditer(html)]
    rows = []
    for i, (pos, hid, title) in enumerate(hits):
        end = hits[i + 1][0] if i + 1 < len(hits) else len(html)
        w = html[pos:end]
        m = re.search(r'house-land-area[^>]*/></i><span class="inline-flex-row"[^>]*>([\d,\.]+)坪', w)
        if not m:
            m = re.search(r'([\d,\.]+)坪', w)
        if not m: continue
        ping = float(m.group(1).replace(',', ''))
        lines = re.findall(r'<span class="line"[^>]*>([^<]{1,10})</span>', w)
        ltype = lines[0] if lines else ''
        urban = next((x for x in lines if '都市土地' in x), '')
        mp = re.search(r'house-place.*?inline-flex-row"[^>]*>([^<]+)<', w, re.S)
        loc = mp.group(1).strip() if mp else ''
        mq = re.search(r'text-26px.*?inline-flex-row"[^>]*>([\d,\.]+)<', w, re.S)
        if not mq: continue
        price = float(mq.group(1).replace(',', ''))
        mu = re.search(r'>([\d,\.]+)(萬|元)/坪<', w)
        unit = price / ping if ping > 0 else 0
        tags = re.findall(r'<span class="tag"[^>]*>([^<]{1,10})<', w)
        dist = loc.split('-')[0]
        rows.append({'id': hid, 'title': title, 'price': price, 'ping': ping,
                     'unit': round(unit, 3), 'ltype': ltype, 'urban': urban, 'loc': loc,
                     'dist': dist, 'tags': tags, 'pin': '置頂' in w,
                     'url': f'https://land.591.com.tw/sale/{hid}'})
    return rows

def scan(city):
    rid = CITY[city]
    path = f'{OUT}/{city}.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path):
            try: done.add(json.loads(ln)['id'])
            except Exception: pass
    s = requests.Session()
    s.headers.update({'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'})
    s.get('https://land.591.com.tw/list?region=%d&kind=11&type=2' % rid, timeout=25)  # cookies
    f = open(path, 'a', buffering=1)
    # 分頁正典：讀 pagination 最大頁碼作循環上界（dup 偵測在續跑情境會誤停）
    MAXPG = 400
    try:
        h0 = s.get(BASE.format(rid=rid, pg=1), timeout=25).text
        nums = [int(x) for x in re.findall(r'paginator[^>]*>.*?(\d+)</span>', h0, re.S)] + \
               [int(x) for x in re.findall(r'class="page-text"[^>]*>(\d+)<', h0)] + \
               [int(x) for x in re.findall(r'<span[^>]*>\s*(\d{1,3})\s*</span>\s*<[^>]*下一頁', h0)]
        if nums:
            MAXPG = max(nums)
            print(city, 'paginator max page', MAXPG, flush=True)
    except Exception as e:
        print(city, 'maxpage probe fail', e, flush=True)
    pg = 1
    while pg <= MAXPG:
        html = None
        for attempt in range(4):
            try:
                r = s.get(BASE.format(rid=rid, pg=pg), timeout=25)
                if r.status_code == 200 and 'sale/' in r.text:
                    html = r.text; break
            except Exception:
                pass
            time.sleep(2 + attempt * 2)
        if html is None:
            print(city, 'page', pg, 'GIVEUP', flush=True); break
        rows = parse(html)
        if not rows:
            print(city, 'page', pg, 'no cards — done', flush=True); break
        new = 0
        for t in rows:
            if t['id'] in done: continue
            done.add(t['id']); new += 1
            f.write(json.dumps(t, ensure_ascii=False) + '\n')
        if pg % 20 == 0 or new == 0:
            print(city, 'page', pg, 'new', new, 'cum', len(done), flush=True)
        pg += 1
        time.sleep(0.4)
    f.close()
    print(city, 'ALL DONE', len(done), flush=True)

if __name__ == '__main__':
    for c in sys.argv[1:] or ['台南市', '高雄市']:
        scan(c)
