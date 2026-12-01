# 任務3D 重作 步驟2：全量詳情抓取（零預篩——候選 100% 抓，失敗必重試並留帳）
# 每筆抓兩個來源：BFF detail（形態/樓層/座標pin）＋ HTML 詳情頁（權狀坪 hid_area 正典）。
import json, os, re, sys, time, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task3/data/d3r')
cand = json.load(open(OUT + '/cand.json'))
CF = OUT + '/det.jsonl'
done = {}
if os.path.exists(CF):
    for ln in open(CF, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):
                done[r['id']] = r
        except Exception:
            pass

f = open(CF, 'a', buffering=1)

def fetch(hid):
    v = {'id': hid, 'ok': False}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                         params={'id': hid}, headers=H, timeout=25).json()
        inf = j.get('info') or {}
        loc = j.get('location') or {}
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        v['shape'] = (g('3', 'Shape') or '').strip()
        v['floor'] = g('2', 'Floor') or ''
        v['age'] = g('1', 'HouseAge') or ''
        v['addr'] = g('2', 'zAddress') or ''
        v['community'] = re.sub(r'<[^>]+>', '', g('2', 'Community') or '')
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 22 < la < 23.5 and 120 < ln_ < 121:
                v['lat'], v['lng'] = la, ln_
        except Exception:
            pass
        v['state'] = ((j.get('ware') or {}).get('state'))
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    try:
        r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
                         headers=H, timeout=25)
        h = r.text
        m = re.search(r'id="hid_area" value="([\d.]+)"', h)
        if m:
            v['qz'] = float(m.group(1))       # 權狀坪數正典
        m2 = re.search(r'"posttime"\s*:\s*"?(\d{10})', h)
        if m2:
            v['posttime'] = int(m2.group(1))
        if '此建案已下架' in h or '已售出' in h[:3000]:
            v['off_shelf'] = True
        v['ok'] = True                        # HTML 到手即 ok（BFF 缺件另行標記）
    except Exception as e:
        v['err_html'] = str(e)[:80]
    return v

todo = [c for c in cand if c['id'] not in done]
print(f'候選 {len(cand)}，已抓 {len(done)}，本輪 {len(todo)}', flush=True)
nfail = 0
for i, c in enumerate(todo, 1):
    v = fetch(c['id'])
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if not v.get('ok'):
        nfail += 1
    if i % 25 == 0:
        print(f'{i}/{len(todo)} fail={nfail}', flush=True)
    time.sleep(0.30)
f.close()
# 彙總：失敗清單（不靜默）
rec = {}
for ln in open(CF, encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('ok'):
            rec[r['id']] = r
    except Exception:
        pass
miss = [c['id'] for c in cand if c['id'] not in rec]
print('DONE 成功', len(rec), '失敗', len(miss), miss[:40], flush=True)
