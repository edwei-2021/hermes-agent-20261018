# 任務3E：土地實價池改「段級」定位——以 591 土地掛牌詳情頁之段→坐標建质心，
# lvr 土地交易依段歸組 → 段級每坪地價中位（元/坪）。無坐標段退回行政區中位。
import json, os, re, statistics as st

B = os.path.expanduser('~/Task3/data/e3e')
L = __import__('pickle').load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))[1]
det = json.load(open(B + '/land_detail.json'))
cand = json.load(open(B + '/land_cand.json'))

def norm_duan(s):
    s = (s or '').replace('\ue0cd', '').replace(' ', '')
    m = re.match(r'^([\u4e00-\u9fff1-9A-Z]+)段', s)
    if m:
        return m.group(1)
    if s and s not in ('暫無',) and len(s) <= 6 and not re.search(r'地號|\d{2,}-?\d*$', s):
        return s  # 詳情頁段名字段常不含「段」
    return ''

# 1) 段→坐標池（591 詳情頁，duan 欄優先，回退地址段名）
pts = {}
for r in cand:
    v = det.get(r['url']) or {}
    if not (v and v.get('ll')):
        continue
    d = norm_duan(v.get('duan') or '') or norm_duan(r.get('addr') or '')
    if d:
        pts.setdefault(d, []).append(tuple(v['ll']))
centroid = {d: (round(st.mean(p[0] for p in v), 6), round(st.mean(p[1] for p in v), 6), len(v))
            for d, v in pts.items()}
print('段坐標質心:', len(centroid))

# 2) lvr 土地交易（鳳山/前鎮）依段歸組
import math
CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))

rows = []
for x in L:
    if x.get('_dist') not in ('鳳山區', '前鎮區'):
        continue
    addr = (x.get('土地位置建物門牌') or '').replace(' ', '').replace('\ue0cd', '')
    d = norm_duan(addr)
    sqm = float(x.get('土地移轉總面積平方公尺') or 0)
    total = int(x.get('總價元') or 0)
    if sqm <= 0 or total <= 0:
        continue
    ping = sqm / 3.3057855
    unit = total / ping  # 元/坪
    if unit < 3000 or unit > 3_000_000:
        continue
    dist = x['_dist']
    km = None
    if d in centroid:
        km = round(hav(CTR, centroid[d][:2]), 2)
    use = (x.get('都市土地使用分區') or '').strip() or (x.get('非都市土地使用編定') or '').strip()
    rows.append({'addr': addr, 'duan': d, 'dist': dist, 'km': km,
                 'date': str(x.get('_date') or ''), 'ping': round(ping, 2),
                 'total': total, 'unit': round(unit), 'use': use,
                 'note': (x.get('備註') or '')[:70]})
json.dump(rows, open(B + '/land_lvr_duan.json', 'w'), ensure_ascii=False)
in5 = [r for r in rows if r['km'] is not None and r['km'] <= 5.0]
print('lvr 土地交易(鳳山前鎮,風除異常)', len(rows), '| 段可定位且5km內', len(in5))

# 3) 段級中位
byd = {}
for r in in5:
    byd.setdefault(r['duan'], []).append(r)
segmed = {}
for d, v in byd.items():
    u = sorted(x['unit'] for x in v)
    segmed[d] = {'n': len(v), 'med': int(st.median(u)), 'p25': int(u[len(u)//4]), 'p75': int(u[len(u)*3//4]),
                 'km': centroid[d][2] and round(hav(CTR, centroid[d][:2]), 2),
                 'lat': centroid[d][0], 'lng': centroid[d][1]}
json.dump(segmed, open(B + '/seg_med.json', 'w'), ensure_ascii=False)
for d, s in sorted(segmed.items(), key=lambda kv: kv[1]['km'] or 99):
    if s['km'] and s['km'] <= 5:
        print(f"  {d} 距{ s['km']}km n={s['n']} 中位{s['med']:,}元/坪 p25-p75 {s['p25']:,}~{s['p75']:,}")
