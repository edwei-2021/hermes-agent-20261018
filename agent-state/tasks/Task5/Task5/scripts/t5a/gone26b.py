# v2 下架26件重掛比對：同區＋同路段巷（精确）＋價差<25% 才算重掛候選
import json, re, os
from pypdf import PdfReader
B = os.path.expanduser('~/Task5/data/t5a')
r = PdfReader(os.path.expanduser('~/HousePurchase/任務5A-台北市-三區域公寓-130件含小公寓分類-2026-11-10.pdf'))
txt = '\n'.join((p.extract_text() or '') for p in r.pages)
marks = [(n, txt.find(k)) for n, k in [('小公寓', '第一章'), ('一般', '第二章'), ('法拍', '第三章'), ('查證', '第四章'), ('附錄', '附錄')]]
marks = sorted([(n, p) for n, p in marks if p >= 0], key=lambda x: x[1])
def chap_of(pos):
    c = '?'
    for n, p in marks:
        if pos >= p:
            c = n
    return c

def core_road(s):
    # 取「X區＋主幹道(含段)＋N巷」；去門牌與弄
    s = re.sub(r'^台北市', '', s or '')
    m = re.match(r'([\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff]+?(?:路|街)(?:[一二三四五六七八九]+段)?(?:\d+巷)?)', s)
    return m.group(1) if m else ''

items = {}
for m in re.finditer(r'5A-(\d+)', txt):
    iid = m.group(1)
    if iid in items:
        continue
    seg = txt[m.start():m.start() + 420]
    pm = re.search(r'([\d,]+)\s*萬', seg)
    am = re.search(r'權狀\s*([\d.]+)\s*坪', seg)
    ad = re.search(r'((?:台北市)?[\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff0-9]+?(?:路|街)[\u4e00-\u9fff0-9巷弄之]*)', seg)
    items[iid] = {'chap': chap_of(m.start()), 'addr': ad.group(1) if ad else '',
                  'road': core_road(ad.group(1) if ad else ''),
                  'price': int(pm.group(1).replace(',', '')) if pm else None,
                  'qz': float(am.group(1)) if am else None}
gone = set(map(str, json.load(open(B + '/pool_diff.json'))['gone']))
newpool = [json.loads(l) for l in open(B + '/台北市_v2.jsonl')]
np_idx = {}
for p in newpool:
    d = (p.get('section_name') or '').replace('市', '')
    road = re.sub(r'^.+?區', '', p.get('road') or '')
    a = d + road
    np_idx.setdefault(a, []).append(p)

main_gone = [i for i, v in items.items() if v['chap'] in ('小公寓', '一般') and i in gone]
out = []
for i in main_gone:
    v = items[i]
    cands = []
    for p in np_idx.get(v['road'], []):
        pr = p.get('price') or 0
        if v['price'] and pr and abs(pr - v['price']) / v['price'] < 0.25:
            cands.append({'id': str(p.get('houseid') or p.get('id')), 'price': pr, 't': (p.get('title') or '')[:34]})
    out.append({'id': i, **v, 'relist': cands[:8]})
    print(i, v['chap'], v['road'], v['price'], '萬 →', f'重掛 {len(cands)} 件' if cands else '同巷無新掛')
json.dump(out, open(B + '/gone26.json', 'w'), ensure_ascii=False, indent=0)
