# 第一階段：現行 100 件逐件复查——下架剔除／總價>1800萬剔除／屋齡>40年剔除
# 編號固化：現行 1..100 寫入 meng_numbers.json，被剔號碼永久保留不重用
import json, os, re, subprocess, time
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
LAND = json.load(open(D('~/.hermes/cache/browser-use/workspace/20261104_013357_7bcf3dc8/meng_land.json')))
BIG = json.load(open(B + '/meng_big.json'))
det = json.load(open(B + '/detail3a.json'))
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'

sel_all = [r for r in BIG if LAND.get(r['id'], {}).get('v') == '有']
sel_all.sort(key=lambda r: r['unit'])
out, band = [], []
for r in sel_all:
    if band and r['unit'] - band[0]['unit'] >= 0.5:
        out += sorted(band, key=lambda y: y['price']); band = []
    band.append(r)
if band: out += sorted(band, key=lambda y: y['price'])
sel = out[:100]
assert len(sel) == 100

def age_of(i):
    a = (det.get(str(i), {}) or {}).get('age') or ''
    m = re.match(r'^(\d+)', a)
    if m: return int(m.group(1))
    if '一' in a or '新' in a or a == '': return None
    return None

def fetch(u):
    return subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', u], capture_output=True, text=True, timeout=25).stdout

numbers = {r['id']: n for n, r in enumerate(sel, 1)}
kept, dropped, err = [], [], 0
for n, r in enumerate(sel, 1):
    age = age_of(r['id'])
    price_now, listed, weird = None, False, False
    for _ in range(2):
        try:
            h = fetch(r['url'])
            m = re.search(r'"price":([0-9]+)', h)
            if m:
                listed = True
                price_now = int(m.group(1)) / 10000.0  # 元→萬
                break
            if len(h) < 40000 or '頁面不存在' in h or '已售出' in h or '已下架' in h:
                listed = False
                break
            weird = True
        except Exception:
            err += 1; time.sleep(2)
    rec = dict(r); rec['num'] = n; rec['age'] = age; rec['price_now'] = price_now; rec['listed'] = listed; rec['weird'] = weird
    why = []
    if weird:
        why.append('狀態異常待覆核')
    elif not listed:
        why.append('已下架')
    if listed and price_now is not None and price_now > 1800: why.append(f'總價{price_now:.0f}萬>1800')
    if age is not None and age > 40: why.append(f'屋齡{age}年>40')
    (dropped if why else kept).append({**rec, 'why': '／'.join(why)})
    if n % 20 == 0: print(n, 'kept', len(kept), 'drop', len(dropped), flush=True)
    time.sleep(0.5)
json.dump(numbers, open(B + '/meng_numbers.json', 'w'), ensure_ascii=False)
json.dump(kept, open(B + '/meng_kept.json', 'w'), ensure_ascii=False)
json.dump(dropped, open(B + '/meng_dropped.json', 'w'), ensure_ascii=False)
print('KEPT', len(kept), 'DROPPED', len(dropped), 'slots', 100 - len(kept), 'err', err)
from collections import Counter
print('drop reasons:', Counter(('已下架' if '已下架' in d['why'] else ('總價' if '總價' in d['why'] else '屋齡')) for d in dropped))
