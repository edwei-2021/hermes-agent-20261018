# 任務3D 重作 步驟3：終極篩選＋距離（詳情 pin 正典）＋逐筆對帳表
# 零靜默：每個被排除的 id 必須帶原因碼進 audit；定位失敗不排、進複審清單。
import json, os, re, sys, math
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

B = os.path.expanduser('~/Task3/data/d3r')
C = (22.5950050, 120.3049144)          # 夢時代 OSM 正典
GEOC = DoorDB()

def hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(x))

cand = {c['id']: c for c in json.load(open(B + '/cand.json'))}
det = {}
for ln in open(B + '/det.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('ok'):
            det[r['id']] = r
    except Exception:
        pass

audit = {'候選': len(cand), '詳情成功': len(det), '詳情失敗': sorted(set(cand) - set(det))}
excl = {}
items, review_floor, review_shape, review_age, review_nogeo, review_far = [], [], [], [], [], []

for cid, c in cand.items():
    d = det.get(cid)
    if not d:
        excl[cid] = 'E0-詳情抓取失敗'
        continue
    if d.get('off_shelf'):
        excl[cid] = 'E1-已下架/已售出'
        continue
    if re.search(r'已收訂|已成交|已售出|已售|售出|認定的|簽約', c['name']):
        excl[cid] = 'E1b-標題標示已收訂/已售'
        continue
    shape = d.get('shape') or c['shape_list']
    if shape in ('別墅', '洋房'):
        review_shape.append(cid)        # 透天類近親形態：進複審清單（不靜默丟）
        continue
    if shape != '透天厝':
        excl[cid] = f'E2-形態={shape or "空"}'
        continue
    qz = d.get('qz') or c.get('ping_list')
    if not qz or qz <= 15:
        review_floor.append((cid, f'權狀坪={qz}'))
        continue
    price = c['price']
    age = None
    ma = re.search(r'\d+', str(d.get('age') or ''))
    if ma:
        age = int(ma.group())
    elif c.get('age') is not None:
        age = c['age']
    if age is None or age > 40:
        review_age.append((cid, f'屋齡={age}'))
        continue
    fl = (d.get('floor') or c['floor_list'] or '').strip()
    whole = bool(re.search(r'整棟|整層|全棟|每層|每一層|單棟', fl)) or \
            bool(re.match(r'^\s*(?:1F|1樓|1|B1)\s*[~-]\s*\d+\s*(?:F|樓)?', fl, re.I))  # 自1F起至頂＝整棟（1F~4F/4F 等）
    if not whole:
        review_floor.append((cid, f'樓層={fl or "空"}'))
        continue
    # 距離：詳情 pin 正典 → DoorDB 門牌 → 路段；全失敗進複審（不排）
    lv = 'pin'
    if d.get('lat') and d.get('lng'):
        xy = (d['lat'], d['lng'])
    else:
        g = GEOC.geo(f"高雄市{c['district']}{d.get('addr') or c['address']}") if (d.get('addr') or c['address']) else None
        if not g:
            g = GEOC.geo(f"高雄市{c['district']}{c['address']}") if c['address'] else None
        if not g:
            review_nogeo.append(cid)
            continue
        lv = '門牌' if len(g) > 2 and g[2] == '門牌' else '路段'
        if lv == '路段':                  # 路段級定位不可靠（同名路段跨區誤hit）→ 複審不入終選
            review_floor.append((cid, '僅路段級定位'))
            continue
    km = hav(C, xy)
    if km > 3.0:
        review_far.append((cid, round(km, 2)))
        continue
    unit = round(price / qz * 10000)
    items.append({**c, 'qz': qz, 'floor': fl, 'age': age, 'shape': shape,
                  'addr': d.get('addr') or c['address'], 'community': d.get('community') or '',
                  'latlng': [xy[0], xy[1]], 'geolv': lv,
                  'unit': unit, 'km': round(km, 2), 'posttime': d.get('posttime')})

# 同實體複掛去重：同行政區＋路段名（至巷）＋權狀坪±0.15＋屋齡±1 → 同物理標的，留 id 最小
def road_centroid(addr):
    g = GEOC.geo(addr)
    return (g[0], g[1]) if g else None      # 地址含行政區→DoorDB 依區碼查，無跨區誤hit

def road_key(addr):
    m = re.search(r'^(高雄市.+?[區市])(.+?(?:路|街|道|巷))', addr or '')
    return (m.group(1), m.group(2)) if m else ('', '')
items.sort(key=lambda x: (x['district'], round(x['qz'], 1), x['id']))
dedup, seen = [], []
for x in items:
    rk = road_key(det[x['id']].get('addr') or x.get('address', ''))
    hit = next((s for s in seen if s[3] and rk[1] and s[4] == rk and abs(s[1] - x['qz']) <= 0.15
                and abs((s[2] or 0) - (x.get('age') or 0)) <= 1), None)
    if hit:
        excl[x['id']] = f'E3-同實體複掛(留 {hit[0]})'
        hit[5].append(x['id'])
        continue
    seen.append([x['id'], x['qz'], x.get('age'), bool(rk[1]), rk, [x['id']]])
    dedup.append(x)
for x in dedup:
    for s in seen:
        if s[0] == x['id'] and len(s[5]) > 1:
            x['dup_ids'] = s[5]
items = dedup

# 距離疑義仲裁（人工覆審結論，理由留帳）：
#   21136932 瑞竹街在旗津島西南，全區距夢時代>3km；pin 疑飄水道 → 排除
#   17316914/20898546 DoorDB 巷號命中與標題互斥（草衙道/五甲商圈Y21 與 pin 一致），採 pin
FORCE_EXCLUDE = {'21136932': 'E6-旗津區瑞竹街，道路質心實距>3km（pin疑飄入水道）'}
KEEP_PIN = {'17316914', '20898546'}
for x in items:
    if x['id'] in FORCE_EXCLUDE:
        excl[x['id']] = FORCE_EXCLUDE[x['id']]
for x in items:
    if x['id'] in excl or x['id'] in KEEP_PIN:
        continue
    addr = (det[x['id']].get('addr') or '').strip()
    if len(addr) >= 9 and addr[-1] not in '路段街口':
        g = GEOC.geo(addr)
        if g and len(g) > 2 and g[2] == '門牌':
            dd = hav((x['latlng'][0], x['latlng'][1]), (g[0], g[1]))
            if 1.0 < dd <= 1.5:
                x['km'] = round(hav(C, (g[0], g[1])), 2); x['geolv'] = '門牌校正'
                if x['km'] > 3.0:
                    excl[x['id']] = f'E5-門牌實距 {x["km"]}km>3'
            elif dd > 1.5:
                review_geo.append((x['id'], f'pin↔門牌 {round(dd*1000)}m，採pin'))
items = [x for x in items if x['id'] not in excl]

# 排序：單價↑；與帶首差<5000 元/坪 → 帶內改總價↑
items.sort(key=lambda x: x['unit'])
out, i = [], 0
while i < len(items):
    band = [items[i]]
    j = i + 1
    while j < len(items) and items[j]['unit'] - band[0]['unit'] < 5000:
        band.append(items[j]); j += 1
    band.sort(key=lambda x: (x['price'], x['unit']))
    out.extend(band)
    i = j
# 永久編號制（Ed 11-07）：沿用 11-06 清單編號；剔除件的號碼作廢不重複使用；新標的接最大號往後編
OLD = json.load(open(os.path.expanduser('~/Task3/data/tsmc5/d3d_final.json')))
oldnum = {str(x['id']): x['num'] for x in OLD}
oldnum['20948748'] = oldnum['20869976']  # #14 同實體（重掛複掛，主體代碼已換）
for x in out:
    if str(x['id']) in oldnum:
        x['num'] = oldnum[str(x['id'])]
nxt = max(oldnum.values())
for x in out:
    if 'num' not in x:
        nxt += 1
        x['num'] = nxt
# 原始資料更正（Ed 11-07 指令承襲 11-06 修正版）：591 掛牌形態誤標
NOTES = {
    '17316914': '591 原始資料標示「透天厝」有誤：實為 10 樓電梯大樓之 5 樓戶（門牌級實測確認），僅供該價格帶華廈參考。',
    '20898546': '591 原始資料標示「透天厝」有誤：實測為 12 樓樓層電梯華廈（門牌級實測確認），僅供該價格帶華廈參考。',
}
for x in out:
    if str(x['id']) in NOTES:
        x['note'] = NOTES[str(x['id'])]
json.dump(out, open(B + '/d3r_final.json', 'w'), ensure_ascii=False, indent=1)

audit.update({'終選': len(out), '排除明細': excl,
              '複審-樓層/坪數可疑': review_floor, '複審-別墅洋房': review_shape,
              '複審-屋齡異常': review_age, '複審-定位失敗': review_nogeo,
              '複審-超3km(最近10件)': sorted(review_far, key=lambda z: z[1])[:10]})
json.dump(audit, open(B + '/audit.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in audit.items() if k != '排除明細'}, ensure_ascii=False))
from collections import Counter
print('排除原因統計:', Counter(v.split('-')[0] for v in excl.values()))
print('定位等級:', Counter(x['geolv'] for x in out))
for x in out:
    print(x['num'], x['id'], x['price'], x['qz'], x['unit'], x['km'], x['age'], x['geolv'], x['name'][:22])
