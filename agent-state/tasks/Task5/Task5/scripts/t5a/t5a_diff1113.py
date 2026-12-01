# 11-13 池雙向 diff：基線(13,698) vs 全新快照；新增清單、下架命中前版清單清單
import json, os
B = os.path.expanduser('~/Task5/data/t5a')
base = set(map(str, json.load(open(B + '/baseline_pool_1113.json'))))
snap = set()
for ln in open(B + '/台北市_1113.jsonl', encoding='utf-8'):
    try:
        snap.add(str(json.loads(ln)['houseid']))
    except Exception:
        pass
added = sorted(snap - base)
gone = sorted(base - snap)
# 前版報告全部收錄 id（主/查證/法拍/電梯章/特別放行）
rep = {}
for grp, fn, keyf in (('主清單', 'main.json', lambda x: x['id']),
                      ('查證章', 'verify.json', lambda x: x['id']),
                      ('電梯章', 'sel5.json', lambda x: x['id'])):
    try:
        for x in json.load(open(B + '/' + fn)):
            rep[str(keyf(x))] = grp
    except Exception:
        pass
try:
    for cid in json.load(open(B + '/auc_ch.json')):
        rep[str(cid)] = '法拍章'
except Exception:
    pass
gone_r = [{'id': g, 'grp': rep.get(g, ''), 'addr': (json.loads(l).get('address') or '')}
          for g in gone for l in [''] if False]  # placeholder
# 位址從基線池檔取
addrmap = {}
for fn in ('台北市.jsonl', '台北市_v2.jsonl'):
    p = B + '/' + fn
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
                addrmap.setdefault(str(r['houseid']), r.get('address') or r.get('street_name') or '')
            except Exception:
                pass
gone_r = [{'id': g, 'grp': rep.get(g, '附錄/前池'), 'addr': addrmap.get(g, '')} for g in gone if g in rep]
json.dump({'baseline_n': len(base), 'snapshot_n': len(snap), 'added_n': len(added), 'gone_n': len(gone),
           'gone_in_report': len(gone_r)}, open(B + '/pool_diff_1113.json', 'w'), ensure_ascii=False)
json.dump(added, open(B + '/added_ids_1113.json', 'w'))
json.dump(gone_r, open(B + '/gone_candidates_1113.json', 'w'), ensure_ascii=False)  # 待詳情覆核，不得直接宣稱下架
print(f"基線 {len(base)} 快照 {len(snap)} 新增 {len(added)} 下架嫌疑 {len(gone)} 命中前版清單待覆核 {len(gone_r)}")
