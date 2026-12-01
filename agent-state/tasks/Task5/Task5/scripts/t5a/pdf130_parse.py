# 解析 130 件舊 PDF：id、地址、總價、權狀坪 → old130.json
from pypdf import PdfReader
import re, json, os
r = PdfReader(os.path.expanduser('~/HousePurchase/任務5A-台北市-三區域公寓-130件含小公寓分類-2026-11-10.pdf'))
txt = '\n'.join((p.extract_text() or '') for p in r.pages)
items = {}
# 每件開頭：5A-<id>（591... 之後到下一個 5A- 或章標題
blocks = re.split(r'(?=5A-\d+)', txt)
for b in blocks[1:]:
    m = re.match(r'5A-(\d+)', b)
    if not m:
        continue
    iid = m.group(1)
    if iid in items:
        continue
    seg = b[:400]
    pm = re.search(r'([\d,]+)\s*萬', seg)
    price = int(pm.group(1).replace(',', '')) if pm else None
    am = re.search(r'權狀\s*([\d.]+)\s*坪', seg)
    qz = float(am.group(1)) if am else None
    # 地址：市/區+路街巷
    ad = re.search(r'(?:台北市|臺北市)?([\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff0-9]+?(?:路|街|巷)[\u4e00-\u9fff0-9巷弄之]*)', seg)
    items[iid] = {'addr': ad.group(1) if ad else '', 'price': price, 'qz': qz}
print('解析件數', len(items))
json.dump(items, open(os.path.expanduser('~/Task5/data/t5a/old130.json'), 'w'), ensure_ascii=False, indent=0)
for k, v in list(items.items())[:5]:
    print(k, v)
