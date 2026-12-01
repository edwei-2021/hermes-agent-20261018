# 5A redo 1120 — S1v2 選件復核＋雙向diff（v6.1口徑全量重筛：六區、A=無電梯公寓現層1-3/≥20坪、B=電梯型(華廈電梯大樓/電梯公寓)>15坪2房以上、兩章總價≤3000萬、單價≤115萬/坪）
import json, os, re
B = os.path.expanduser('~/Task5/data/t5a')
ZH = {'中山區', '松山區', '大安區', '中正區', '信義區', '大同區'}
pool = {}
for ln in open(f'{B}/台北市_1120.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('houseid'): pool[str(r['houseid'])] = r
    except Exception: pass
sel = json.load(open(f'{B}/t5a3_sel1116.json'))
pub, nospec, gone_old = {}, set(), set()
for ln in open(f'{B}/pubfac_dom.jsonl', encoding='utf-8'):
    r_ = json.loads(ln)
    i = str(r_['id'])
    if r_.get('pub') is not None and not r_.get('gone'): pub[i] = r_['pub']
    elif r_.get('gone'): gone_old.add(i)
    else: nospec.add(i)
main = {str(x['id']): x for x in json.load(open(f'{B}/main.json'))}
se4 = {str(x['id']): x for x in json.load(open(f'{B}/sel5.json'))}
def qzof(i):
    q = (main.get(i) or se4.get(i) or {}).get('qz')
    if not q and i in pool: q = pool[i].get('area')
    return q or 0
def up(r):
    try: return float(r.get('unitprice') or 0)
    except Exception: return 0
def floor_cur(fl):
    m = re.search(r'(\d+)\s*[Ff樓]', str(fl or ''))
    return int(m.group(1)) if m else None
HARD = re.compile(r'(出售共有|共有物|應有部分|持分出售|公同共有|分割協議|法拍|競拍|法院|查封|強制執行|套房)')
def room_ge2(r):
    rm = str(r.get('room') or '')
    if not rm: return None          # 無格局 → 待人工
    return rm[0] in '二兩2三3四4五5'
# 上一章 membership
oldA = [str(i) for i in sel['A']]
oldB = [i for i in map(str, sel['Bcand']) if qzof(i) and i in pub and pub[i] / qzof(i) <= 0.201]
def pass_thr(i):
    r = pool.get(i)
    return bool(r) and 0 < up(r) <= 115 and 0 < (r.get('price') or 0) <= 3000
A_keep = [i for i in oldA if i in pool and pass_thr(i)]
B_keep = [i for i in oldB if i in pool and pass_thr(i)]
A_gone = [i for i in oldA if i not in pool]
B_gone = [i for i in oldB if i not in pool]
A_over = [i for i in oldA if i in pool and not pass_thr(i)]
B_over = [i for i in oldB if i in pool and not pass_thr(i)]
# 全量新筛
known = set(oldA) | set(map(str, sel['Bcand']))
A_new, B_new, B_noroom = [], [], []
for i, r in pool.items():
    if i in known or r.get('type') != '2' or r.get('is_newhouse'): continue
    if (r.get('section_name') or '') not in ZH: continue
    if not (0 < (r.get('price') or 0) <= 3000 and 0 < up(r) <= 115): continue
    t = str(r.get('title') or '') + str(r.get('community_name') or '')
    if HARD.search(t): continue
    sh, area = r.get('shape_name'), r.get('area') or 0
    if sh == '公寓' and '電梯' not in t:
        if area >= 20 and (floor_cur(r.get('floor')) or 9) <= 3:
            A_new.append(i)
    elif sh in ('華廈', '電梯大樓') or (sh == '公寓' and '電梯' in t):
        if area > 15:
            g = room_ge2(r)
            if g is True and i not in pub and i not in nospec:
                B_new.append(i)
            elif g is True:
                pass  # pub已有，S3直接算
            elif g is None and i not in nospec:
                B_noroom.append(i)
def core(a):
    return re.sub(r'[0-9巷弄號之\-]', '', str(a or ''))[:8]
relist = {}
cores = {}
for i, r in pool.items():
    c = (r.get('section_name') or '') + core(r.get('address'))
    cores.setdefault(c, []).append(i)
for i in A_gone + B_gone:
    old = None
    for src in (main, se4):
        if i in src: old = src[i]; break
    addr = (old or {}).get('addr') if old else None
    if not addr: continue
    c = str((old or {}).get('sec', '')) + core(addr)
    hits = [j for j in cores.get(c, []) if j != i]
    if hits: relist[i] = hits[:3]
out = {'A_keep': A_keep, 'B_keep': B_keep, 'A_gone': A_gone, 'B_gone': B_gone,
       'A_over': A_over, 'B_over': B_over, 'A_new': A_new, 'B_new': B_new,
       'B_noroom': B_noroom, 'relist': relist,
       'A_all_prev': len(oldA), 'B_all_prev': len(oldB)}
json.dump(out, open(f'{B}/t5a3_redo1120_s1.json', 'w'), ensure_ascii=False, indent=0)
print('A', out['A_all_prev'], 'keep', len(A_keep), 'gone', len(A_gone), '漲破/破3000', len(A_over), 'new', len(A_new))
print('B', out['B_all_prev'], 'keep', len(B_keep), 'gone', len(B_gone), '破線', len(B_over),
      'new需補公設比', len(B_new), '無格局', len(B_noroom))
print('下架件池內另掛線索', len(relist))
