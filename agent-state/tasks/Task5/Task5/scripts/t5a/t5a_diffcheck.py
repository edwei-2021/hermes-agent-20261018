# 重掃對帳：① 下架件命中現行主清單/查證章 ② 新增580件餵進管線
import json
B = '/home/kevin/Task5/data/t5a'
d = json.load(open(B + '/pool_diff.json'))
gone, added = set(d['gone']), set(d['added'])
main = json.load(open(B + '/main.json'))
ver = json.load(open(B + '/verify.json'))
m_hit = [x['id'] for x in main if x['id'] in gone]
v_hit = [x['id'] for x in ver if x['id'] in gone]
print(f'下架命中主清單: {len(m_hit)}/{len(main)} -> {m_hit}')
print(f'下架命中查證章: {len(v_hit)}/{len(ver)}')
json.dump(sorted(added), open(B + '/added_ids.json', 'w'))
# 新增件行政區粗估（列表層就有區域欄，先粗圈三區域行政區再抓詳情）
from collections import Counter
add = set(map(str, added))
c = Counter()
for ln in open(B + '/台北市_v2.jsonl', encoding='utf-8'):
    t = json.loads(ln)
    if str(t['houseid']) in add:
        c[t['section_name']] += 1
print('新增件行政區分布:', dict(c.most_common()))
tgt = ('中山區', '大同區', '中正區', '松山區', '大安區', '信義區', '萬華區')
n = sum(v for k, v in c.items() if k in tgt)
print(f'其中目標行政區（可能入三區域）: {n} 件 → 需抓詳情')
