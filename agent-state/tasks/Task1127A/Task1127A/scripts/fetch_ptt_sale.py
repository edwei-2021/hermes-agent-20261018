# 1127A 來源4 PTT home-sale：近期[賣/台北/*]文章→內文解析(地址/坪/價/樓)→門牌庫定位→3km
import sys, os, json, time, re, subprocess
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
DIST_ALT = '|'.join(d[:2] for d in DISTRICTS)

def curl(url):
    r = subprocess.run(['curl', '-s', '-m', '20', '--doh-url', 'https://1.1.1.1/dns-query',
                        '-A', 'Mozilla/5.0 (X11; Linux x64) Chrome/131.0 Safari/537.36', url],
                       capture_output=True, timeout=35)
    return r.stdout.decode('utf-8', 'ignore')

posts = {}
for pg in range(1, 5):
    h = curl(f'https://www.ptt.cc/bbs/home-sale/index{pg}.html')
    for m in re.finditer(r'<div class="title">[^<]*<a[^>]*href="(/bbs/home-sale/P-?\d+\.html)"[^>]*>([^<]+)</a>', h):
        href, title = m.group(1), m.group(2).strip()
        tm = re.search(r'\[賣/台北/((' + DIST_ALT + r')區?)\]', title)
        if tm:
            posts[href] = title
    time.sleep(1.0)
print('PTT 範圍內賣房文章', len(posts), flush=True)

out, supp = [], []
for href, title in posts.items():
    art = curl('https://www.ptt.cc' + href)
    body_m = re.search(r'<div class="r-atom[^>]*">.*?<pre[^>]*>(.*?)</pre>', art, re.S)
    body = re.sub(r'<[^>]+>', ' ', body_m.group(1) if body_m else art)
    body = re.sub(r'\s+', ' ', body)
    addr = re.search(r'(台北市[一-龥0-9\-]{2,4}區[一-龥0-9\-]{1,30}?(?:路|街|道)(?:[一二三四五六七八九1-9]段)?(?:[一-龥0-9\-]{1,10}巷)?(?:[一-龥0-9\-]{1,8}弄)?(?:之?[一-龥0-9\-]{1,8}號)?)', body)
    pg_ = re.search(r'(?:坪數|權狀|建坪)[：:]*\s*([\d.]+)\s*坪', body) or re.search(r'([\d.]+)\s*坪', body)
    wan = re.search(r'(?:總價|開價|售價|價格)[：:]*\s*([\d,]{3,8})\s*萬', body)
    fl = re.search(r'(?:樓層|坪數)\s*[：:]*\s*([\d]+(?:\s*[/／-]\s*\d+)?)[^,\n]{0,6}樓', body)
    typ = next((t for t in ('公寓', '電梯', '華廈', '大樓', '透天') if t in body), '')
    ping = float(pg_.group(1)) if pg_ else None
    price = int(wan.group(1).replace(',', '')) if wan else None
    rec = {'id': href.split('/')[-1], '來源': 'PTT', '標題': title[:50], '地址': addr.group(1) if addr else '',
           '坪': ping, '總價萬': price, '樓層': fl.group(1).replace(' ', '') if fl else '', '類型線索': typ,
           'url': 'https://www.ptt.cc' + href}
    placed = False
    if addr and (ping is None or ping >= 15):
        g = geo(addr.group(1))
        if g:
            dm, ok = in3k(g[0], g[1])
            if ok:
                rec['距離m'] = dm; rec['定位'] = g[2]
                out.append(rec); placed = True
    if not placed:
        supp.append(rec)
    time.sleep(1.0)
out.sort(key=lambda x: (x.get('距離m') or 9e9))
save_json(out, D + 'sale_ptt.json')
save_json(supp, D + 'sale_ptt_supp.json')
print('PTT 3km內(含坪數未滿15者已排除):', len(out), '未定位/待核:', len(supp))
