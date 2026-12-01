# 5A-3 1116：補抓缺物件規格之電梯候選（BFF 需 Accept+timestamp 參數；ware/areaTips 新架構）
# 空回應→m.591 雙態判生死：死=gone、活=nospec；增量附掛到 pubfac_dom.jsonl
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json, text/plain, */*'}
sel = json.load(open(B + '/t5a3_sel1116.json'))
dom = set()
for ln in open(B + '/pubfac_dom.jsonl', encoding='utf-8'):
    dom.add(str(json.loads(ln)['id']))
todo = [i for i in sel['Bcand'] if i not in dom]
print('todo', len(todo), flush=True)
S = requests.Session()
S.headers.update({'User-Agent': H['User-Agent']})

def num(v):
    try:
        return float(str(v).replace('坪', '').strip())
    except Exception:
        return None

def alive_check(cid):
    for att in range(3):
        try:
            r = S.get(f'https://m.591.com.tw/v2/sale/{cid}', allow_redirects=True, timeout=20)
            t = r.text
            if 'detail' in r.url and len(t) > 40000 and '591售屋網' in t:
                return True
            if len(t) < 20000 or '不存在' in t or '已下架' in t or '無此' in t:
                return False
        except Exception:
            pass
        time.sleep(2 + att * 2)
    try:
        r = S.get(f'https://sale.591.com.tw/home/house/detail/2/{cid}.html', timeout=20)
        return not (len(r.text) < 20000 or '不存在' in r.text)
    except Exception:
        return None

f = open(B + '/pubfac_dom.jsonl', 'a', encoding='utf-8', buffering=1)
np_ = ng = nn = 0
for n, hid in enumerate(todo, 1):
    got = False
    for att in range(4):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                             params={'id': hid, 'timestamp': int(time.time() * 1000), '__v__': 1},
                             headers=H, timeout=25).json()
        except Exception:
            time.sleep(3 + att * 2)
            continue
        w = j.get('ware') or {}
        at = j.get('areaTips') or {}
        main = num((at.get('mainarea') or {}).get('value')) or (w.get('mainarea') or 0) or None
        aux = num((at.get('subarea') or {}).get('value'))
        pub = num((at.get('pubarea') or {}).get('value')) or (w.get('pubarea') or 0) or None
        if pub:
            f.write(json.dumps({'id': hid, 'main': main, 'aux': aux, 'pub': pub}, ensure_ascii=False) + '\n')
            np_ += 1
            got = True
            break
        if w:  # 有 ware 但無公設數據
            f.write(json.dumps({'id': hid, 'nospec': True}) + '\n')
            nn += 1
            got = True
            break
        time.sleep(2 + att * 2)
    if not got:
        st = alive_check(hid)
        if st is False:
            f.write(json.dumps({'id': hid, 'gone': True}) + '\n')
            ng += 1
        else:
            f.write(json.dumps({'id': hid, 'nospec': True}) + '\n')
            nn += 1
    if n % 15 == 0:
        print(f'PUBFAC1116 {n}/{len(todo)} spec={np_} nospec={nn} gone={ng}', flush=True)
    time.sleep(0.9)
print(f'PUBFAC1116_DONE spec={np_} nospec={nn} gone={ng}', flush=True)
