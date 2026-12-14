import json, collections
rows = [json.loads(l) for l in open('/home/kevin/Task1212/data/sale_pool.jsonl')]
print('池件數', len(rows))
print('單件欄位:', sorted(rows[0].keys()))
c = collections.Counter()
sn = collections.Counter()
for r in rows:
    c[str(r.get('build_purpose'))] += 1
    if r.get('street_name'): sn[r['street_name']] += 1
print('build_purpose:', dict(c))
print('street_name 非空件數:', sum(sn.values()), ' road 數:', len(sn))
print('TOP road:', sn.most_common(12))
# section 分布
sec = collections.Counter(str(r.get('section_name')) for r in rows)
print('section:', dict(list(sec.items())[:8]))
