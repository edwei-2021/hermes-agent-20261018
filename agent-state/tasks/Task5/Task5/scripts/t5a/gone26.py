# 下架26件診斷：①區分章別 ②新池找同地址重掛(新ID) ③輸出清單供實價查證
import json, re, os
from pypdf import PdfReader
B = os.path.expanduser('~/Task5/data/t5a')
r = PdfReader(os.path.expanduser('~/HousePurchase/任務5A-台北市-三區域公寓-130件含小公寓分類-2026-11-10.pdf'))
txt = '\n'.join((p.extract_text() or '') for p in r.pages)
# 章界
marks = [('小公寓', txt.find('第一章')), ('一般', txt.find('第二章')), ('法拍', txt.find('第三章')),
         ('查證', txt.find('第四章')), ('附錄', txt.find('附錄'))]
marks = [(n, p) for n, p in marks if p >= 0]
marks.sort(key=lambda x: x[1])

def chap_of(pos):
    c = '?'
    for n, p in marks:
        if pos >= p:
            c = n
    return c

items = {}
for m in re.finditer(r'5A-(\d+)', txt):
    iid = m.group(1)
    if iid in items:
        continue
    seg = txt[m.start():m.start() + 420]
    pm = re.search(r'([\d,]+)\s*萬', seg)
    am = re.search(r'權狀\s*([\d.]+)\s*坪', seg)
    ad = re.search(r'([\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff0-9]+?(?:路|街|巷)[\u4e00-\u9fff0-9巷弄之]*)', seg)
    items[iid] = {'chap': chap_of(m.start()), 'addr': ad.group(1) if ad else '',
                  'price': int(pm.group(1).replace(',', '')) if pm else None,
                  'qz': float(am.group(1)) if am else None}
gone = set(map(str, json.load(open(B + '/pool_diff.json'))['gone']))
# 新池索引：addr-ish 用 road+district 字串比對
newpool = [json.loads(l) for l in open(B + '/台北市_v2.jsonl')]
def norm(s):
    return re.sub(r'[之\-]', '', s or '')
np_idx = {}
for p in newpool:
    a = norm(p.get('section_name', '') + p.get('road', ''))
    np_idx.setdefault(a, []).append(p)

main_gone = [i for i, v in items.items() if v['chap'] in ('小公寓', '一般') and i in gone]
ver_gone = [i for i, v in items.items() if v['chap'] == '查證' and i in gone]
print(f'主清單下架 {len(main_gone)} | 查證下架 {len(ver_gone)}')
out = []
for i in main_gone:
    v = items[i]
    key = norm(v['addr'])
    cands = []
    for a, lst in np_idx.items():
        if key and (key in a or a in key):
            for p in lst:
                pr = p.get('price') or 0
                if v['price'] and abs(pr - v['price']) / v['price'] < 0.25:
                    cands.append({'id': p.get('houseid') or p.get('id'), 'price': pr,
                                  'road': p.get('road'), 'title': (p.get('title') or '')[:30]})
    out.append({'id': i, **v, 'relist': cands[:6]})
    tag = f"重掛候選 {len(cands)}" if cands else '同址無新掛'
    print(i, v['chap'], v['addr'], v['price'], '萬', tag)
json.dump(out, open(B + '/gone26.json', 'w'), ensure_ascii=False, indent=0)
