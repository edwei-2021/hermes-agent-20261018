# 5A redo 1120 — S1v3：新增件只算「1113快照之後新掛」(不在1113池)，1113既有但未入章者屬當時複核範圍、不重複納入
import json, os, re
B = os.path.expanduser('~/Task5/data/t5a')
pool1120, pool1113 = {}, {}
tgt = {'p20': pool1120, 'p13': pool1113}
for fn, d in (('台北市_1120.jsonl', 'p20'), ('台北市_1113.jsonl', 'p13')):
    for ln in open(f'{B}/{fn}', encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('houseid'):
                tgt[d][str(r['houseid'])] = r
        except Exception: pass
s1 = json.load(open(f'{B}/t5a3_redo1120_s1.json'))
A_full = s1['A_new_all'] if isinstance(s1.get('A_new_all'), list) else s1['A_new']
B_full = s1['B_new_all'] if isinstance(s1.get('B_new_all'), list) else s1['B_new']
# v6.1 複核詞彙：非住宅/增建/頂加/陽台外推/純投資招租 排除；A章也要求2房以上有廳
VICE = re.compile(r'(店面|店辦|店住|商辦|辦公|工業|倉庫|車位|陽台外推|陽台加窗|增建|違建|頂加|套房|雅房|整層出租|出租中|包租|代管|月租|月收|收租)')
def ok2(r):
    rm = str(r.get('room') or '')
    return (not rm) or rm[0] in '二兩2三3四4五5'
def viced(r):
    return bool(VICE.search(str(r.get('title') or '') + str(r.get('community_name') or '')))
A_full = [i for i in A_full if i in pool1120 and not viced(pool1120[i]) and ok2(pool1120[i])]
B_full = [i for i in B_full if i in pool1120 and not viced(pool1120[i])]
A_new = [i for i in A_full if i not in pool1113]
B_new = [i for i in B_full if i not in pool1113]
# 下架件座標/地址：main/sel5 → 1113池 fallback
addr_of = {}
for src in ('main.json', 'sel5.json'):
    for x in json.load(open(f'{B}/{src}')):
        addr_of[str(x['id'])] = (x.get('sec') or x.get('section_name') or '', x.get('addr') or '')
for i, r in pool1113.items():
    addr_of.setdefault(i, (r.get('section_name') or '', r.get('address') or ''))
def core(a): return re.sub(r'[0-9巷弄號之\-]', '', str(a or ''))[:8]
def sec_core(addr):
    m = re.match(r'(?:台北市)?([\u4e00-\u9fa5]{1,3}區)?(.*)', str(addr or ''))
    return (m.group(1) or '') + core(m.group(2) or addr)
cores = {}
for i, r in pool1120.items():
    cores.setdefault((r.get('section_name') or '') + core(r.get('address')), []).append(i)
relist = {}
for i in s1['A_gone'] + s1['B_gone']:
    sec, addr = addr_of.get(i, ('', ''))
    key = sec_core(addr) if addr and '區' in str(addr) else (sec + core(addr))
    if not key.strip(): continue
    hits = [j for j in cores.get(key, []) if j != i]
    if hits: relist[i] = hits[:3]
s1.update({'A_new': A_new, 'B_new': B_new, 'relist': relist,
           'A_new_all': len(s1['A_new']), 'B_new_all': len(s1['B_new'])})
json.dump(s1, open(f'{B}/t5a3_redo1120_s1.json', 'w'), ensure_ascii=False, indent=0)
print('新掛(1113後) A', len(A_new), 'B需補公設比', len(B_new), '| 另掛線索', len(relist))
