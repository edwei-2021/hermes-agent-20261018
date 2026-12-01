# 任務5B 步驟6：入選件 HTML 覆核（電梯文案／已收訂／已售出／已下架）＋最終選定
import json, os, re, sys, time, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5B/data/t5b')
items = json.load(open(OUT + '/sel5b_raw.json'))
CF = OUT + '/elev5b.jsonl'
done = {}
if os.path.exists(CF):
    for ln in open(CF, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): done[r['id']] = r
        except Exception: pass

f = open(CF, 'a', buffering=1)
todo = [x for x in items if x['id'] not in done]
print(f'入選 {len(items)}，已覆核 {len(done)}，本輪 {len(todo)}', flush=True)
slp = 1.2
for i, x in enumerate(todo, 1):
    hid = x['id']
    v = {'id': hid, 'ok': False}
    try:
        h = ''
        for t_ in range(5):
            r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
                             headers=H, timeout=25)
            h = r.text
            if len(h) > 30000: break
            time.sleep(2 + 2 * t_)
        if len(h) < 30000:
            v['err'] = f'short {len(h)}B'
        else:
            ctx = re.findall(r'.{8}電梯.{6}', h)
            hits = [c for c in ctx if '無電梯' not in c]
            v['elev_ctx'] = (hits[0].strip() if hits else ('無電梯' if '無電梯' in h else ''))
            v['reserved'] = '已收訂' in h[:4000]
            v['sold'] = '已售出' in h[:4000]
            v['off_shelf'] = ('此建案已下架') in h or ('已下架' in h[:4000])
            if x.get('room') in (None, 0):
                m = re.search(r'(\d+)\s*房', re.sub(r'<[^>]+>', ' ', h))
                v['room_html'] = int(m.group(1)) if m else None
            v['ok'] = True
    except Exception as e:
        v['err'] = str(e)[:80]
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    f.flush()
    if i % 20 == 0:
        print(f'{i}/{len(todo)}', flush=True)
    time.sleep(slp)
f.close()
print('ELEV5B DONE', flush=True)
