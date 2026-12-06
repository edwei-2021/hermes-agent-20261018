# 1127A 來源6 PTT home-sale：近期[租/台北/*]含「車位」文章→內文(地址/月租/形態)→門牌庫定位→3km
# Ed 12-02 新增（三來源調查方案3）。出租車位池；純機械在報告/watch層排除（既有邏輯）。
import sys, os, re, time, subprocess
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
from t1127lib import park_class

DIST_ALT = '|'.join(d[:2] for d in DISTRICTS)

def curl(url):
    r = subprocess.run(['curl', '-s', '-m', '20', '--doh-url', 'https://1.1.1.1/dns-query',
                        '-A', 'Mozilla/5.0 (X11; Linux x64) Chrome/131.0 Safari/537.36', url],
                       capture_output=True, timeout=35)
    return r.stdout.decode('utf-8', 'ignore')

posts = {}
for pg in range(1, 21):
    h = curl(f'https://www.ptt.cc/bbs/home-sale/index{pg}.html')
    for m in re.finditer(r'<div class="title">[^<]*<a[^>]*href="(/bbs/home-sale/P-?\d+\.html)"[^>]*>([^<]+)</a>', h):
        href, title = m.group(1), m.group(2).strip()
        if '車位' not in title:
            continue
        # [租/台北/中山]、[問]、[出租] 都收；內文再核台北市與距離
        tm = re.search(r'\[(?:租|問|出租)/?(台北|問)?', title)
        if tm:
            posts[href] = title
    time.sleep(1.0)
print('PTT home-sale 車位文章', len(posts), flush=True)

out, supp = [], []
for href, title in posts.items():
    art = curl('https://www.ptt.cc' + href)
    body_m = re.search(r'<div class="r-atom[^>]*">.*?<pre[^>]*>(.*?)</pre>', art, re.S)
    body = re.sub(r'<[^>]+>', ' ', body_m.group(1) if body_m else art)
    body = re.sub(r'\s+', ' ', body)
    addr = re.search(r'(台北市[一-龥0-9\-]{2,4}區[一-龥0-9\-]{1,30}?(?:路|街|道)(?:[一二三四五六七八九1-9]段)?(?:[一-龥0-9\-]{1,10}巷)?(?:[一-龥0-9\-]{1,8}弄)?(?:之?[一-龥0-9\-]{1,8}號)?)', body) or \
           re.search(r'(台北市[一-龥0-9\-]{2,4}區[一-龥0-9\-]{1,20}(?:路|街|道))', title)
    rent_m = re.search(r'(?:月租|租金|每月)[：:]*\s*\$?\s*([\d,]{4,6})', body) or \
             re.search(r'([\d,]{4,5})\s*元', body)
    mon = int(rent_m.group(1).replace(',', '')) if rent_m else None
    if mon and not (500 <= mon <= 30000):
        mon = None
    cls = park_class(title + ' ' + body[:600])
    rec = {'id': href.split('/')[-1].replace('.html', ''), '來源': 'PTT', '標題': title[:50],
           '地址': addr.group(1) if addr else '', '月租': str(mon) if mon else '',
           '分類': cls, '形態標': cls, 'url': 'https://www.ptt.cc' + href}
    placed = False
    if addr:
        g = geo(addr.group(1))
        if g:
            dm, ok = in3k(g[0], g[1])
            rec.update({'lat': str(g[0]), 'lng': str(g[1]), '距離m': dm, '定位': g[2]})
            if ok:
                out.append(rec); placed = True
    if not placed:
        supp.append(rec)
    time.sleep(1.0)
out.sort(key=lambda x: x.get('距離m', 9e9))
save_json(out, D + 'park_ptt_rent.json')
save_json(supp, D + 'park_ptt_rent_supp.json')
print('PTT車位出租 3km池', len(out), '未定位/超出:', len(supp))
