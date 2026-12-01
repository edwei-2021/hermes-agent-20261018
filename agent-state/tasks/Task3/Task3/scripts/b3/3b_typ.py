# 任務3B 建物形態判定：每個房屋標的 → typ（透天厝/華廈/電梯大樓/公寓/未知）
# 優先級：1) 實登同門牌直接命中（建物型態欄）2) 同路段同坪數實價多數決 3) 現況文字線索（X樓(頂樓)/1至X樓/ elevator）4) 地址樓層 5) 未知
import json, os, pickle, re, collections

B = os.path.expanduser('~/.hermes/cache/scratch/b3')
LVR = {'台南市': os.path.expanduser('~/.hermes/cache/lvr/lvr_tn.pkl'),
       '高雄市': os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl')}
ROWS = json.load(open(f'{B}/rows3b.json'))
FW = str.maketrans('０１２３４５６７８９', '0123456789')

def norm(s):
    return (s or '').translate(FW).replace('臺南', '台南')

def typ_of(t):
    t = t or ''
    if any(k in t for k in ('透天', '免治', '別墅', '洋房')) or ('連' in t and '合建' in t): return '透天厝'
    if re.match(r'^[\d一二三四五六七八九十]+樓公寓', t): return '透天厝'  # 實登X樓公寓=透天
    if '華廈' in t or '華夏' in t: return '華廈'
    if '大楼' in t or '大樓' in t: return '電梯大樓'
    if '公寓' in t: return '公寓'
    return None

SALE = {}
for city, p in LVR.items():
    H, _ = pickle.load(open(p, 'rb'))
    SALE[city] = H

def door_hit(addr):
    a = norm(addr)
    m = re.search(r'(\d+)之?\d*號', a)
    if not m: return None
    key = a.split('區')[-1]  # 市區門牌尾段
    hits = []
    for r in SALE.get(a[:3], []):
        ra = norm(r.get('土地位置建物門牌') or '')
        if key and key in ra:
            t = typ_of(r.get('建物型態'))
            if t: hits.append(t)
    if hits:
        return collections.Counter(hits).most_common(1)[0][0]
    return None

CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十一':11,'十二':12,'十四':14,'十五':15}
def text_guess(t):
    s = norm(t['why'] + ' ' + t.get('rr','') + ' ' + t['addr'])
    for cn, dg in (('十','10'),('九','9'),('八','8'),('七','7'),('六','6'),('五','5'),('四','4'),('三','3'),('二','2'),('一','1')):
        s = s.replace(cn + '樓', dg + '樓').replace(cn + '至', dg + '至')
    if '華廈' in s: return '華廈'
    if '透單' in s or '透天' in s or '整棟' in s: return '透天厝'
    if re.search(r'未(?:保|辦保|辦登|未保)存?登記|未辦保存', s): return '透天厝(推定)'  # 未保存登記多為低樓層透天/鐵皮
    if re.search(r'[电梯電梯]', s): return '電梯大樓' if re.search(r'(七|八|九|十|1[0-9]|[7-9])\s*樓', s) else '華廈'
    m = re.search(r'(\d{1,2})\s*樓\s*[（(]?\s*頂樓', s)
    if m and int(m.group(1)) <= 6: return '透天厝'
    m = re.search(r'(\d)\s*至\s*(\d)\s*樓', s)
    if m and int(m.group(2)) <= 6: return '透天厝'
    a = norm(t['addr'])
    for cn, dg in (('十一','11'),('十二','12'),('十','10'),('九','9'),('八','8'),('七','7'),('六','6'),('五','5'),('四','4'),('三','3'),('二','2'),('一','1')):
        a = a.replace(cn + '樓', dg + '樓')
    m2 = re.search(r'(\d{1,2})\s*樓(?:之)?\d*號?', a)
    if m2:
        fl = int(m2.group(1))
        m3 = re.search(r'之\s*(\d{1,2})\s*樓', a)  # 「12樓之3」→樓層12
        if m3: fl = int(m3.group(1))
        if '地下' in a: return '電梯大樓(推定)'
        if fl >= 7: return '電梯大樓'
        if fl >= 4: return '華廈(推定)'
        return '公寓(推定)'
    return '未知'

EXTRA = json.load(open(f'{B}/extra3b.json')) if os.path.exists(f'{B}/extra3b.json') else {}
res = {}
cnt = collections.Counter()
for t in ROWS:
    if t['kind'] != '房屋': continue
    ty = door_hit(t['addr'])
    src = '實登同門牌'
    if not ty:
        ty = text_guess(t)
        src = '未知' if ty == '未知' else '現況/地址推定'
    if ty == '未知':
        cs = EXTRA.get(t['url'], {}).get('sale_cands') or []
        def cls(x):
            if '透天' in x or '別墅' in x: return '透天厝'
            if re.match(r'^[\d一二三四五六七八九十]+樓公寓', x): return '透天厝'  # 實登X樓公寓=透天
            if '公寓' in x: return '公寓'
            if '華廈' in x: return '華廈'
            if '大樓' in x or '華夏' in x: return '電梯大樓'
            return None
        def vote(rows):
            vc = collections.Counter(cls(c['typ']) for c in rows if c.get('typ') and cls(c['typ']))
            return vc.most_common(1) if vc else []
        v = vote([c for c in cs if c.get('same')]) or vote(cs)
        if v and v[0][1] >= 3:
            ty = v[0][0]; src = '周邊實價多數決'
    if ty == '未知' and os.path.exists(f'{B}/serp3b.json'):
        g = json.load(open(f'{B}/serp3b.json')).get(t['url'], {}).get('guess')
        if g:
            ty = g[0]; src = '透明房訊/網路'
    res[t['url']] = {'typ': ty, 'src': src}
    cnt[ty] += 1
json.dump(res, open(f'{B}/typ3b.json', 'w'), ensure_ascii=False, indent=1)
print(cnt.most_common())
for t in ROWS:
    if t['kind'] == '房屋' and res[t['url']]['typ'] == '未知':
        print('未知:', t['city'], t['district'], t['addr'][:32], '|', (t['why'] or '')[:40])
