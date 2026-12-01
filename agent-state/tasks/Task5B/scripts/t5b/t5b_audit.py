# 任務5B 步驟5：入選件產權性質稽核（BFF title+remark：地上權/使用權/法拍/持分 等命中→帳）
import json, os, re, time, requests

B = os.path.expanduser('~/Task5B/data/t5b')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
BAD = re.compile(r'地上權|用户使用權|使用權|法拍|拍賣|法院|查封|強制執行|債權|標售|破產|督促|讓渡|持分|共有權|應有部分|部分產權|二分之一|三分之一|四分之一|(?<![\d/])[123]\s*/\s*[234](?![\d/])')
items = json.load(open(B + '/sel5b_raw.json'))
done = {}
fp = B + '/audit5b.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln); done[r['id']] = r
        except Exception: pass

with open(fp, 'a', encoding='utf-8') as f:
    n = 0
    for x in items:
        cid = x['id']
        if cid in done: continue
        title, rmk = '', ''
        ok = False
        for attempt in range(2):
            try:
                j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                                 params={'id': cid}, headers=H, timeout=25).json()
                if 'ware' in j or 'title' in j:
                    title = j.get('title') or ''
                    w = j.get('ware') or {}
                    rmk = re.sub(r'<[^>]+>', ' ', str(w.get('remark') or ''))
                    ok = True
                    break
            except Exception: pass
            time.sleep(2.0)
        hit = BAD.findall(f'{title} {rmk}')
        f.write(json.dumps({'id': cid, 'ok': ok, 'title': title[:100],
                            'hit': sorted(set(hit)), 'rl': len(rmk),
                            'rmk': re.sub(r'\s+', ' ', rmk)[:400]}, ensure_ascii=False) + '\n')
        f.flush()
        done[cid] = {'hit': hit}
        n += 1
        time.sleep(1.4)
        if n % 30 == 0:
            print(f'{n} done | 命中 {sum(1 for v in done.values() if v.get("hit"))}', flush=True)
hits = {k: v['hit'] for k, v in done.items() if v.get('hit')}
print(f'ALL {len(done)} | 產權疑慮命中 {len(hits)}')
for k, v in hits.items():
    print(k, v)
