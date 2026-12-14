import json, re, os, collections
WS = '/home/kevin/.hermes/cache/browser-use/workspace/20261204_004449_550a8851'
full = {}
for l in open(WS + '/rent_pages.jsonl'):
    r = json.loads(l); full[r['id']] = r['txt']
kind3 = {}
for l in open(WS + '/rent_kind3.jsonl'):
    r = json.loads(l); kind3[r['id']] = r['txt']
print('full', len(full), 'kind3', len(kind3), 'kind3-new', len(set(kind3) - set(full)))

def parse(txt):
    # 找出 區-路段 / 坪數 / 價
    m = re.search(r'([東南西北香山]區)-([^|]+)', txt)
    addr = m.group(0).replace('-|', '-') if m else None
    mp = re.search(r'([\d.]+)坪', txt)
    pj = float(mp.group(1)) if mp else None
    mv = re.search(r'([\d,]+)元/月', txt)
    v = int(mv.group(1).replace(',', '')) if mv else None
    return addr, pj, v

rows = []
bad = 0
for rid, txt in full.items():
    addr, pj, v = parse(txt)
    if not addr or not v:
        bad += 1
        continue
    road = re.sub(r'[0-9巷弄]*$', '', re.split(r'巷|弄', addr.split('-', 1)[1])[0]) if addr else None
    rows.append({'id': rid, 'addr': addr, 'road': road, 'ping': pj, 'rent': v,
                 'in_kind2': rid not in kind3, 'in_kind3': rid in kind3, 'txt': txt})
print('parsed', len(rows), 'bad', bad)
roads = sorted({r['road'] for r in rows if r['road']})
print('unique roads', len(roads))
json.dump(rows, open('/home/kevin/Task1212/data/rent_591.json', 'w'), ensure_ascii=False)
json.dump(roads, open('/home/kevin/Task1212/data/rent_roads.json', 'w'), ensure_ascii=False)
print('sample roads:', roads[:15])
