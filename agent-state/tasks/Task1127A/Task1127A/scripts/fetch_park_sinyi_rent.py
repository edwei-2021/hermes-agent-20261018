# 1127A 車位出租來源2（Ed 12-02）：信義租賃池標題含車位者 → houseno 詳情座標（快取）→ 3km
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
import threading
from concurrent.futures import ThreadPoolExecutor
POOL_S = os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl')

cand = {}
for ln in open(POOL_S, encoding='utf-8'):
    r = json.loads(ln)
    t = r.get('title') or ''
    if '車位' not in t and '停車' not in t:
        continue
    try:
        pg = float(r.get('ping') or 0) or None
    except Exception:
        pg = None
    try:
        pr = int(str(r.get('price') or 0).replace(',', '')) or None
    except Exception:
        pr = None
    if pg and pg > 15:
        continue
    if pr and pr > 30000:
        continue
    cand[r['code']] = {'code': r['code'], 'title': t[:60], 'ping': pg, 'rent': pr,
                       'addr': r.get('address') or '', 'sec': r.get('district') or ''}
print('信義車位出租候選', len(cand), flush=True)

own = D + 'park_syrent_detail.jsonl'
cache = {}
if os.path.exists(own):
    for ln in open(own, encoding='utf-8'):
        try:
            v = json.loads(ln); cache[v['code']] = v
        except Exception:
            pass
LK = threading.Lock()
fh = open(own, 'a', buffering=1)
H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}

def fetch(code):
    v = {'code': code}
    try:
        h = requests.get(f'https://www.sinyi.com.tw/rent/houseno/{code}', headers=H, timeout=25).text
        mc = re.search(r"'(12[01]\.\d{4,})'\s*==\s*''[^']*'(2[25]\.\d{4,})'", h)
        if not mc:
            mc2 = re.search(r'(2[25]\.\d{4,})[\'",\s]+(12[01]\.\d{4,})', h)
            if mc2:
                v.update({'lat': float(mc2.group(1)), 'lng': float(mc2.group(2)), 'ok': 1})
        else:
            v.update({'lng': float(mc.group(1)), 'lat': float(mc.group(2)), 'ok': 1})
        if not v.get('ok'):
            v['err'] = 'no_coord'
        ma = re.search(r'[一-龥]{2,4}市[一-龥]{2,6}[區市][一-龥0-9]{2,25}(?:路|街|巷|道|段)[一-龥0-9]{0,14}', h)
        if ma:
            v['addr'] = ma.group(0)
        for w in ('坡道機械', '坡道平面', '機械', '塔位', '塔式', '平面', '坡道'):
            if w in h:
                v['ptxt'] = w
                break
    except Exception as e:
        v['err'] = str(e)[:60]
    with LK:
        fh.write(json.dumps(v, ensure_ascii=False) + '\n'); cache[code] = v
    return v

todo = [c for c in cand if c not in cache or not cache[c].get('ok') or 'ptxt' not in cache[c]]
print('待抓詳情', len(todo), '/', len(cand), flush=True)
with ThreadPoolExecutor(6) as ex:
    list(ex.map(fetch, todo))

out = []
for code, r in cand.items():
    v = cache.get(code) or {}
    if not v.get('lat'):
        continue
    dm, ok = in3k(v['lat'], v['lng'])
    if not ok:
        continue
    try:
        pg = float(str(v.get('qz') or r.get('ping') or '').replace(',', '')) or None
    except Exception:
        pg = r.get('ping')
    try:
        pr = int(str(v.get('total') or r.get('rent') or 0).replace(',', '')) or None
    except Exception:
        pr = r.get('rent')
    if pg and pg > 15:
        continue
    txt = r['title']
    px = (v.get('ptxt') or '')
    out.append({'code': code, '來源': '信義', '標題': txt, '形態標': px,
                '分類': park_class(txt + ' ' + px),
                '坪': pg, '月租': pr,
                '每坪': round(pr / pg) if (pr and pg) else None,
                '地址': v.get('addr') or r['addr'],
                'url': 'https://www.sinyi.com.tw/rent/houseno/%s' % code,
                '距離m': dm, 'lat': v['lat'], 'lng': v['lng']})
out.sort(key=lambda x: x['距離m'] or 9e9)
save_json(out, D + 'park_sinyi_rent.json')
print('信義車位出租 3km池%s' % len(out))
