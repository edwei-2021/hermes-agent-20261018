# -*- coding: utf-8 -*-
"""剔除 1房違反件（≥2房規則）：20957136 桓桓溫州 1房1廳1衛。修 t5b_sel 房型規則漏洞（原只比對 room==1）。"""
import json, os, re
B = os.path.expanduser('~/Task5B/data/t5b')
sel = json.load(open(B + '/sel5b.json', encoding='utf-8'))
ex = json.load(open(B + '/excl5b.json', encoding='utf-8'))
exids = {str(e['id']) for e in ex}

def one_room(rm):
    rm = str(rm or '')
    m = re.match(r'^(\d+)房', rm)
    return bool(m) and int(m.group(1)) < 2

bad = [x for x in sel if one_room(x.get('room'))]
for x in bad:
    if str(x['id']) not in exids:
        ex.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
                   'reason': f'1房型（格局 {x.get("room")}，違反 ≥2房 規則）'})
new = [x for x in sel if not one_room(x.get('room'))]
json.dump(new, open(B + '/sel5b.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(ex, open(B + '/excl5b.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('剔除1房:', [str(x['id']) for x in bad], '剩:', len(new))
print('ch1=%d ch3=%d excl=%d' % (sum(1 for x in new if x['chap'] == 'ch1'),
                                 sum(1 for x in new if x['chap'] == 'ch3'), len(ex)))

# 修管線規則（下次重掃不再漏）
p = os.path.expanduser('~/Task5B/scripts/t5b/t5b_sel.py')
s = open(p, encoding='utf-8').read()
old = "    if room in (1, '1'):"
new_ = "    if re.match(r'^\\d+房', str(room or '')) and int(re.match(r'^(\\d+)房', str(room)).group(1)) < 2:"
if old in s and 're.match' not in s.split(old)[0][-200:]:
    s = s.replace(old, new_, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('t5b_sel 房型規則已修')
else:
    print('t5b_sel 需手動確認', old in s)
