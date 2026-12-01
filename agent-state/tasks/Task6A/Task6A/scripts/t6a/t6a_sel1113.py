# 任務6A 步驟2：3km 圓心預篩（大安泰順街50巷29號）→ 出售/租屋/套房 候選
import json, os, sys, re
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB, tm2_to_wgs
import math

D = os.path.expanduser('~/Task6A/data/t6a')
CENTER_ADDR = '台北市大安區泰順街50巷29號'
NEAR = {'大安區', '中正區', '信義區', '文山區', '中山區', '萬華區'}

db = DoorDB('/mnt/d/h-data/geo/door_taipei.db')
c = db.geo(CENTER_ADDR)
assert c and c[2] == '門牌', f'中心定位失敗: {c}'
CLAT, CLON = c[0], c[1]
print(f'center {CENTER_ADDR} → ({CLAT},{CLON}) level={c[2]}', flush=True)

def hav(la1, lo1, la2, lo2):
    R = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2-la1), math.radians(lo2-lo1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

gcache = {}
def geo(addr):
    if addr in gcache: return gcache[addr]
    v = db.geo(addr)
    gcache[addr] = v
    return v

def dist_of(sec_addr):
    """回傳 (distance, level) 或 None"""
    if not sec_addr: return None
    g = geo('台北市' + sec_addr)
    if not g: return None
    return hav(CLAT, CLON, g[0], g[1]), g[2]

# ---- 出售候選（公寓、2房+、非新建/廣告）----
EXCL = re.compile(r'車位|停車位|地上權|使用權|法拍|拍賣|強制|增建開發|都更|容積|產權份額|持分')
sale = [json.loads(l) for l in open(f'{D}/台北市_sale_6A1113.jsonl', encoding='utf-8')]
cand_sale = []
for r in sale:
    if r.get('shape_name') != '公寓': continue
    if r.get('section_name') not in NEAR: continue
    if r.get('is_newhouse') or r.get('is_pro_advertisement'): continue
    tags = r.get('tag') or ''
    if isinstance(tags, list): tags = ' '.join(map(str, tags))
    t = (r.get('title') or '') + tags
    if EXCL.search(t): continue
    m = re.search(r'(\d+)\s*房', r.get('room') or '')
    if m and int(m.group(1)) < 2: continue
    if not m and '房' not in (r.get('room') or ''): continue
    dd = dist_of(r.get('section_name', '') + (r.get('address') or ''))
    if not dd: 
        r['_geo'] = 'fail'; cand_sale.append(r); continue  # 定位失敗也送詳情(坐標最終判定)
    dkm, lvl = dd
    if dkm <= 4.5:  # 道路級誤差 buffer，最終以詳情坐標 ≤3km 判定
        r['_dgeo'] = round(dkm, 2); r['_glvl'] = lvl
        cand_sale.append(r)
print(f'sale cand (公寓 2房+ 鄰近預篩): {len(cand_sale)}', flush=True)
json.dump([{'id': r['houseid'], 'dgeo': r.get('_dgeo'), 'glvl': r.get('_glvl'),
            'price': r.get('price'), 'sec': r.get('section_name'), 'addr': r.get('address')}
           for r in cand_sale], open(f'{D}/cands_sale_1113.json', 'w'), ensure_ascii=False)

# ---- 租屋：整層住家、無電梯(公寓)、2房+ ----
rent = [json.loads(l) for l in open(f'{D}/台北市_rent_6A1113.jsonl', encoding='utf-8')]
cand_rent, cand_suite = [], []
for r in rent:
    sec = r.get('sec_addr') or ''
    if not sec or sec[:3] not in NEAR: continue
    dd = dist_of(sec)
    if not dd: continue
    dkm, lvl = dd
    if r['type'] == '整層住家':
        if r.get('elevator'): continue
        m = re.search(r'(\d+)\s*房', r.get('layout') or '')
        if m and int(m.group(1)) < 2: continue
        if dkm <= 3.3:
            r['_dgeo'] = round(dkm, 2); r['_glvl'] = lvl
            cand_rent.append(r)
    else:  # 套房（獨立/分租）
        if dkm <= 3.3:
            r['_dgeo'] = round(dkm, 2); r['_glvl'] = lvl
            cand_suite.append(r)
print(f'rent 整層(無電梯2房+) cand: {len(cand_rent)} | 套房 cand: {len(cand_suite)}', flush=True)
json.dump(cand_rent, open(f'{D}/cands_rent_1113.json', 'w'), ensure_ascii=False)
json.dump(cand_suite, open(f'{D}/cands_suite_1113.json', 'w'), ensure_ascii=False)

# 中心點存檔
json.dump({'addr': CENTER_ADDR, 'lat': CLAT, 'lng': CLON}, open(f'{D}/center.json', 'w'), ensure_ascii=False)
print('SEL_DONE', flush=True)
