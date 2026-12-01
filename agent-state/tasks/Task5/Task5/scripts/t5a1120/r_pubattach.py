# 公設比% 掛回：pub% = round((權狀qz − 主建main − 附建aux) ÷ qz × 100)；無 main/aux 時用 pub÷qz 對照
import json, os
D = os.path.expanduser('~/Task5/data/t5a1120')
dom = {}
for p in (D + '/pubfac_dom.jsonl', os.path.expanduser('~/Task5/data/t5a/pubfac_dom.jsonl')):
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
                if r.get('pub'):
                    dom[str(r['id'])] = r
            except Exception:
                pass
det = {}
import glob
for p in sorted(glob.glob(D + '/det_*.jsonl')):
    for ln in open(p, encoding='utf-8'):
        try:
            r = json.loads(ln)
            det[str(r['id'])] = r
        except Exception:
            pass
n_set = 0
for fn in ('sel5.json', 'main.json', 'prev_sel5.json'):
    fp = D + '/' + fn
    if not os.path.exists(fp):
        continue
    items = json.load(open(fp, encoding='utf-8'))
    flat = items if isinstance(items, list) else [x for v in items.values() for x in (v if isinstance(v, list) else [v])]
    for x in flat:
        if not isinstance(x, dict) or x.get('pub'):
            continue
        i = str(x.get('id'))
        qz = x.get('qz') or (det.get(i) or {}).get('qz')
        d = dom.get(i)
        if not qz or not d:
            continue
        if d.get('main') is not None:
            aux = d.get('aux') or 0
            v = (qz - d['main'] - aux) / qz * 100
        elif d.get('pub'):
            v = d['pub'] / qz * 100
        else:
            continue
        if 0 <= v <= 60:
            x['pub'] = round(v)
            n_set += 1
    json.dump(items, open(fp, 'w', encoding='utf-8'), ensure_ascii=False)
#  elevator 章依②口徑剔除公設比>20% → excl5
if os.path.exists(D + '/sel5.json') and os.path.exists(D + '/excl5.json'):
    sel5 = json.load(open(D + '/sel5.json', encoding='utf-8'))
    excl5 = json.load(open(D + '/excl5.json', encoding='utf-8'))
    keep = []
    n_drop = 0
    for x in sel5:
        if isinstance(x, dict) and x.get('pub') and x['pub'] > 20:
            excl5.append({'id': x.get('id'), 'addr': x.get('addr'), 'why': f"公設比 {x['pub']}%（>20%，掛牌頁登載推算）"})
            n_drop += 1
        else:
            keep.append(x)
    json.dump(keep, open(D + '/sel5.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(excl5, open(D + '/excl5.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('PUBFILT drop', n_drop, 'sel5剩', len(keep))
print('PUBATTACH set', n_set)
