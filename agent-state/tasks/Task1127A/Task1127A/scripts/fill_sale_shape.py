# 1127A 591售格局回填（Ed 12-03：套房≥3或衛浴≥3另歸一類）
# BFF sale/detail ware.room/toilet/hall，增量緩存 data/sale_shape.jsonl；2.6s/件＋429退避
import sys, os, json, time, random, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import UA, D
import requests

H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
FA = D + 'sale_shape.jsonl'
have = {}
try:
    for ln in open(FA, encoding='utf-8'):
        r = json.loads(ln)
        have[str(r['id'])] = r
except FileNotFoundError:
    pass

sale = json.load(open(D + 'sale_591.json', encoding='utf-8'))
todo = [r for r in sale if r['距離m'] <= 1200 and str(r['id']) not in have]
print('591售 ≤1.2km 需回填格局:', len(todo), flush=True)
f = open(FA, 'a', encoding='utf-8')
consec = 0
for i, r in enumerate(todo, 1):
    ok = False
    for a in range(3):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail?id=%s' % r['id'], headers=H, timeout=20).json()
            w = j.get('ware') or {}
            if w:
                d = j.get('description')
                desc = (d.get('context') if isinstance(d, dict) else d) or ''
                if isinstance(desc, list):
                    desc = ' '.join(map(str, desc))
                rec = {'id': r['id'], 'room': w.get('room'), 'hall': w.get('hall'),
                       'toilet': w.get('toilet'),
                       'suite_t': max([int(x) for x in re.findall(r'(\d+)\s*(?:間)?套房', (r.get('標題') or '') + ' ' + str(desc))] or [0])}
                f.write(json.dumps(rec, ensure_ascii=False) + '\n'); f.flush()
                ok = True; consec = 0
                break
        except Exception:
            pass
        time.sleep(4 + 4 * a)
    if not ok:
        consec += 1
        if consec >= 4:
            print('BFF 連續限流，休息 240s', flush=True); time.sleep(240); consec = 0
    if i % 20 == 0:
        print('進度', i, len(todo), flush=True)
    time.sleep(2.2 + random.random() * 1.2)
f.close()
print('SHAPE_DONE 累計', len(have) + len(todo), flush=True)
