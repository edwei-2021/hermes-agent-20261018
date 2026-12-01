# verify 章對 main 章複掛比對：同價＋同樓層＋坪數差<0.15＋同路段 → 同實體，移出查證章入附錄
import json, re
B = '/home/kevin/Task5/data/t5a1120'
main = json.load(open(B + '/main.json'))
verify = json.load(open(B + '/verify.json'))
excl = json.load(open(B + '/excluded.json'))

def roadkey(a):
    t = re.sub(r'(路|街|道)\d*段?.*$', r'\1', a.split('區')[-1])
    return a.split('區')[0] + t

mkeys = {}
for x in main:
    mkeys.setdefault((x['price'], str(x.get('floor')), roadkey(x['addr'])), []).append(x)

keep_v, moved = [], 0
for x in verify:
    k = (x['price'], str(x.get('floor')), roadkey(x['addr']))
    hit = [m for m in mkeys.get(k, []) if abs((m['qz'] or 0) - (x['qz'] or 0)) < 0.15]
    if hit:
        excl.append({'id': x['id'], 'addr': x['addr'],
                     'why': f"同一標的複掛（保留 5A-{hit[0]['id']}，持分已登記版）"})
        moved += 1
        print(f"VERIFY複掛 {x['id']} -> 保留 {hit[0]['id']} | {x['price']}萬 {x['qz']}坪 | {x['addr']}")
    else:
        keep_v.append(x)
json.dump(verify, open(B + '/verify_bak.json', 'w'), ensure_ascii=False)
json.dump(keep_v, open(B + '/verify.json', 'w'), ensure_ascii=False)
json.dump(excl, open(B + '/excluded.json', 'w'), ensure_ascii=False)
print(f'查證章移出 {moved} 件複掛 | 查證章剩 {len(keep_v)} | 排除 {len(excl)}')
