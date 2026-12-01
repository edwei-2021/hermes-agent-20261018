import json, time, urllib.request
W = json.load(open('/home/kevin/Task1127A/data/watch_status.json', encoding='utf-8'))
reg = {}
for l in open('/home/kevin/Task1127A/data/watchlist.jsonl', encoding='utf-8'):
    r = json.loads(l)
    reg[r['key']] = r
off = [g for g in W['off_none']] + [reg.get(k, {'key': k}) for k in W['off_carry']]
out = []
for n, g in enumerate(off):
    key = g['key']
    src, code = key.split(':', 1)
    rec = dict(key=key, src=src, id=code, addr=g.get('addr'), price=g.get('price'),
               off_since=g.get('off_since'), ev=g.get('ev'), first=g.get('first_seen'))
    if src == '591售':
        url = 'https://sale.591.com.tw/home/house/detail/2/%s.html' % code
        rec['url'] = url
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            r = urllib.request.urlopen(req, timeout=15)
            rec['page'] = r.status
            if r.status == 200:
                t = r.read().decode('utf-8', 'ignore')
                rec['size'] = len(t)
                rec['gone'] = 1 if ('已下架' in t or '物件已下架' in t) else 0
        except Exception as e:
            rec['page'] = getattr(e, 'code', str(e)[:30])
    elif src == '591租':
        try:
            req = urllib.request.Request('https://m.591.com.tw/v2/rent/' + code,
                                         headers={'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'})
            r = urllib.request.urlopen(req, timeout=15)
            rec['page'] = r.status
            if r.status == 200:
                body = r.read().decode('utf-8', 'ignore')
                i = body.find('"title":"')
                rec['title'] = body[i + 9:i + 9 + body[i + 9:].find('"')] if i >= 0 else ''
        except Exception as e:
            rec['page'] = getattr(e, 'code', str(e)[:30])
    else:
        rec['url'] = g.get('url')
        try:
            req = urllib.request.Request(rec['url'], headers={'User-Agent': 'Mozilla/5.0'})
            rec['page'] = urllib.request.urlopen(req, timeout=15).status
        except Exception as e:
            rec['page'] = getattr(e, 'code', str(e)[:30])
    out.append(rec)
    if n % 10 == 0:
        print('probe', n, key, rec.get('page'))
    time.sleep(0.7)
json.dump(out, open('/home/kevin/Task1127A/data/off_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('DONE', len(out), Counter(str(r.get('page')) for r in out))
