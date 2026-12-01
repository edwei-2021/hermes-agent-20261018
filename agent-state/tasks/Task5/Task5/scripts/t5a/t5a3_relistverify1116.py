# -*- coding: utf-8 -*-
# 11-16 v2 覆核第二層：對 relist 候選抓桌面詳情頁 → 驗證 200＋售屋詳情路由＋地址同路段/同巷
import json, os, re, time, requests

D = os.path.expanduser('~/Task5/data/t5a')
GOVP = D + '/t5a3_gonedetail1116.json'
GOV = json.load(open(GOVP))
FW = str.maketrans('０１２３４５６７８９', '0123456789')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'
S = requests.Session(); S.headers.update({'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'})
ROADB = re.compile(r'([\u4e00-\u9fff]{1,3}[區市])([\u4e00-\u9fff0-9]+?(?:路|街|道)(?:[一二三四五六七八九十\d]+段)?)')

def norm(a):
    return (a or '').translate(FW).replace('臺北市', '').replace('台北市', '')

def base_of(a):
    m = ROADB.search(norm(a))
    return (m.group(1) + m.group(2)) if m else None

def lanes_of(a):
    a = norm(a)
    return set(re.findall(r'\d+巷|\d+弄', a))

def page_info(hid):
    try:
        r = S.get(f'https://sale.591.com.tw/home/house/detail/2/{hid}.html', timeout=15, allow_redirects=True)
        if r.status_code != 200 or '/home/house/detail/' not in str(r.url):
            return None
        t = r.text
        m = re.search(r'"address"\s*:\s*"([^"]+)"', t) or re.search(r'itemprop="streetAddress" content="([^"]+)"', t)
        addr = (m.group(1) if m else '')
        pm = re.search(r'"price"\s*:\s*"?(\d{3,6})"?', t)
        ttl = re.search(r'<title>([^<]{5,80})</title>', t)
        if not addr:  # meta description 兜底
            dm = re.search(r'name="description" content="([^"]{10,200})', t)
            addr = dm.group(1) if dm else ''
        return {'addr': addr, 'price': int(pm.group(1)) if pm else None, 'title': (ttl.group(1) if ttl else '')[:60]}
    except Exception:
        return None

for k, g in GOV.items():
    dead_base = base_of(g['addr']); dead_lanes = lanes_of(g['addr'])
    kept = []
    for r_ in g.get('relist') or []:
        info = page_info(r_['id'])
        time.sleep(1.0)
        if not info:
            continue
        cb = base_of(info['addr'])
        cl = lanes_of(info['addr'])
        confirmed = bool(cb and dead_base and cb == dead_base and (not dead_lanes or (dead_lanes & cl)))
        road_only = bool(cb and dead_base and cb == dead_base)
        kept.append({**r_, 'addr': info['addr'][:60], 'price': info['price'],
                     'confirmed': confirmed, 'same_road': road_only})
    g['relist'] = [r_ for r_ in kept if r_['same_road']]
    print(k, g['addr'], '-> relist confirmed', sum(1 for r_ in g['relist'] if r_['confirmed']),
          'same-road', len(g['relist']), flush=True)
    json.dump(GOV, open(GOVP, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('VERIFY_DONE')
