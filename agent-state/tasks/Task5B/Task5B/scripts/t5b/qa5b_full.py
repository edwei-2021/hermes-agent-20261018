# -*- coding: utf-8 -*-
"""任務5B 全report交貨前總體檢：資料層＋線上存活雙通道。"""
import json, os, math, re, time, requests

B = os.path.expanduser('~/Task5B/data/t5b')
sel = json.load(open(B + '/sel5b.json', encoding='utf-8'))
audit = [json.loads(l) for l in open(B + '/audit5b.jsonl', encoding='utf-8') if l.strip()]
AU = {str(a['id']): a for a in audit}
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]
P = 0.005

def z3in(lat, lng):
    pts = [(p[1], p[0]) for p in Z3] + [(Z3[0][1], Z3[0][0])]  # (x=lng, y=lat)
    c = False
    for i in range(3):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        if (y1 > lat) != (y2 > lat) and lng < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            c = not c
    return c

FAIL = []
def chk(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f' | {detail}' if detail else ''))
    if not ok:
        FAIL.append(name + ' ' + detail)

ch1 = [x for x in sel if x['chap'] == 'ch1']
ch3 = [x for x in sel if x['chap'] == 'ch3']
chk('章節拆分', len(ch1) + len(ch3) == len(sel) and len(sel) == 28, f'ch1={len(ch1)} ch3={len(ch3)}')
chk('無重复ID', len({str(x["id"]) for x in sel}) == len(sel), f'{len(sel)} 件')

for x in sel:
    cid = str(x['id'])
    if not (x['price'] <= 3500):
        FAIL.append(f'價格超 {cid} {x["price"]}')
    if not (x.get('lat') and x.get('lng')):
        FAIL.append(f'無座標 {cid}')
    elif not z3in(x['lat'], x['lng']):
        FAIL.append(f'Z3外 {cid} {x["lat"]},{x["lng"]}')
    u = round(x['price'] * 10000 / x['qz'])
    if not (50000 <= u <= 3000000):
        FAIL.append(f'每坪異常 {cid} {u}')
    a = AU.get(cid, {})
    blob = (str(x.get('title') or '') + str(x.get('room') or '')).lower()
    t = str(x.get('title') or '')
    if re.search(r'使用權|地上權', blob) or re.search(r'車位', re.sub(r'可另買車位|加購車位|可停汽車', '', t)):
        FAIL.append(f'關鍵字 {cid} {t}')
    m = re.match(r'^(\d+)房', str(x.get('room') or ''))
    if m and int(m.group(1)) < 2:
        FAIL.append(f'1房 {cid} {x.get("room")}')
    if a.get('auc'):
        FAIL.append(f'法拍 {cid}')
    if x['chap'] == 'ch3':
        if not (x['qz'] > 15):
            FAIL.append(f'電梯章坪數 {cid} {x["qz"]}')
        if x['elev'] not in ('yes', 'unknown'):
            FAIL.append(f'電梯旗標 {cid} {x["elev"]}')

# 複掛殘留：同價+qz±0.2+pin<200m
def dist(a, b):
    return math.hypot((a['lat'] - b['lat']) * 111000, (a['lng'] - b['lng']) * 111000 * math.cos(math.radians(a['lat'])))

left = []
S = sorted(sel, key=lambda v: v['price'])
for i in range(len(S)):
    for j in range(i + 1, len(S)):
        a, b = S[i], S[j]
        if a['price'] != b['price']:
            continue
        if abs(a['qz'] - b['qz']) <= 0.2 and dist(a, b) < 200 and a.get('floor') == b.get('floor'):
            left.append((a['id'], b['id'], a.get('floor')))
chk('複掛殘留＝0（同價+坪±0.2+pin<200m）', len(left) == 0, str(left))
print('無座標/越界/關鍵字/法拍/房型/電梯章 細項 FAIL:', [f for f in FAIL if not f.startswith(('章節', '無重复', '複掛'))] or '無')

# 線上存活：全部 link_id 走售屋正典格式
sess = requests.Session()
sess.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
dead, blocked = [], []
for x in sel:
    lid = str(x.get('link_id') or x['id'])
    url = f'https://sale.591.com.tw/home/house/detail/2/{lid}.html'
    ok = False
    for att in range(4):
        try:
            r = sess.get(url, timeout=15)
            t = r.text
            if r.status_code == 429 or len(t) < 5000:
                time.sleep(6 * (att + 1))
                continue
            ok = True
            if '房源已下架' in t or '已下架' in t[:3000]:
                dead.append(lid)
            break
        except Exception as e:
            time.sleep(4)
    if not ok:
        blocked.append(lid)
    time.sleep(1.2)
chk('掛牌連結全部200非短頁(429已重試)', len(blocked) == 0, str(blocked))
chk('全部掛牌中（無已下架）', len(dead) == 0, str(dead))
print('RESULT FAILS:', len(FAIL), FAIL[:10])
