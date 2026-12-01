import json, re

B = '/home/kevin/Task5/data/t5a'
raw = open(B + '/_auc_tp.json').read()
items = []
for ln in raw.splitlines():
    if ln.startswith('data:'):
        j = json.loads(ln[5:])
        items = json.loads(j['result']['content'][0]['text'])['items']
        break

CN = {'一': '1', '二': '2', '三': '3', '四': '4', '五': '5', '六': '6', '七': '7', '八': '8', '九': '9'}

def norm(s):
    s = re.sub(r'\s', '', s or '')
    s = re.sub(r'([一二三四五六七八九])段', lambda m: CN[m.group(1)] + '段', s)
    return s

def key(addr):
    """主幹道(含段) + 巷號；取「區」後段解析。"""
    tail = norm(addr)
    if '區' in tail:
        tail = tail.split('區')[-1]
    m = re.match(r'([一-龥A-Za-z0-9]+?(?:之\d+)?(?:路|街|道)(?:\d+段)?)(?:([\d]+)巷)?', tail)
    if not m:
        return None, None
    return m.group(1), (m.group(2) if m.group(2) else None)

f5 = json.load(open(B + '/final.json'))
hits = []
for it in items:
    a_addr = it.get('address') or f"{it.get('town','')}{it.get('address_norm','')}"
    a_road, a_lane = key(a_addr)
    if not a_road:
        continue
    for x in f5:
        x_road, x_lane = key(x.get('addr') or '')
        if not x_road or x_road != a_road:
            continue
        # 段已正規化；巷號兩側都有→須相等；法拍有巷而591無巷→同路段邻近，標「疑邻近」
        if a_lane and x_lane and a_lane != x_lane:
            continue
        lv = '同巷' if (a_lane and x_lane) else '同路段'
        hits.append({'id': x['id'], 'addr': x['addr'], 'auc_addr': a_addr, 'lv': lv,
                     'lot': it.get('lot_key'), 'floor_price': it.get('floor_price'),
                     'round': it.get('sale_round'), 'status': it.get('status')})
        print(f"法拍碰撞[{lv}]:", x['id'], x['addr'], '×', a_addr, it.get('sale_round'), (it.get('floor_price') or 0)/10000, '萬')
json.dump(hits, open(B + '/auc_hit_ids.json', 'w'), ensure_ascii=False)
print('碰撞件數:', len({h['id'] for h in hits}), '/ 法拍在售件:', len(items))
