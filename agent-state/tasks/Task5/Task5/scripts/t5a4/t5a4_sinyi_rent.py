# 任務5A-4 ③b 信義租屋路段候選全列（地址僅到路段、精確距離待核）
import json, os, re, time, unicodedata, math, csv, sys
import requests
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'}
CLAT, CLNG = 25.0517485, 121.5433763
D = os.path.expanduser('~/Task5/data/t5a4/')
def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '')
def dist(lat, lng): return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)
lanes = json.load(open(D + 'lanes300.json'))
ROADS = {x['road'] for x in lanes}
STEMS = {re.sub(r'([一二三四五六七八九])段$', '', r) for r in ROADS}
door = {}; lanemin = {}
sys.path.insert(0, os.path.expanduser('~/Task3/scripts/tsmc5'))
from doorlib import tm2_to_wgs
for row in csv.reader(open('/mnt/d/h-data/geo/tpe_door_202611.csv', encoding='utf-8')):
    if len(row) < 11 or not row[9] or row[1] != '63000040': continue
    road, lane, nong, hao = N(row[4]), N(row[6]), N(row[7]), N(row[8])
    if road not in ROADS: continue
    try: e, n = float(row[9]), float(row[10])
    except: continue
    m = re.match(r'(\d+)號', hao)
    if m:
        door.setdefault((road, lane, nong), {})[int(m.group(1))] = (e, n)
        lanemin.setdefault((road, lane), []).append((e, n))
# 路段最近距離（中心到該路段任一门牌最小）
ROADMIN = {}
for (road, lane), pts in lanemin.items():
    ROADMIN.setdefault(road, min(math.hypot(e - 304524.3591944512, n - 2772197.249342555) for e, n in pts))
out = []
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    if r.get('district') != '中山區': continue
    a = N(r.get('address') or '') + ' ' + N(r.get('title') or '')
    hit = next((s for s in STEMS if s in a), None)
    if not hit: continue
    rec = {'code': r['code'], '地址(池)': r.get('address'), '標題': (r.get('title') or '')[:50],
           '月租': r.get('price'), '坪': r.get('ping'), '樓層': r.get('floor'), '格局': r.get('lay'),
           '路段': hit, '路段最近m': round(ROADMIN.get(hit, 9999)),
           'url': f"https://www.sinyi.com.tw/rent/houseno/{r['code']}"}
    full = N(r.get('address') or '') + ' ' + N(r.get('title') or '')
    dd = None; lvl = '路段(待核)'
    g = re.search(r'([一-龥]{2,8}(?:路|街)(?:[一二三四五六七八九]段)?)(\d+)巷(?:(\d+)弄)?(?:(\d+)號)?', full)
    if g:
        road, ln_, ng, ho = g.group(1), g.group(2) + '巷', g.group(3) or '', g.group(4)
        if ho and (road, ln_, ng) in door and int(ho) in door[(road, ln_, ng)]:
            e, n = door[(road, ln_, ng)][int(ho)]; la, lg = tm2_to_wgs(e, n)
            dd = round(dist(la, lg)); lvl = '門牌'
        elif (road, ln_) in lanemin:
            pts = lanemin[(road, ln_)]
            dd = round(min(math.hypot(e - 304524.3591944512, n - 2772197.249342555) for e, n in pts)); lvl = '巷最近'
    rec.update({'地址(標題)': (g.group(0) if g else ''), '距離m': dd, '定位': lvl})
    out.append(rec)
out.sort(key=lambda x: (x.get('距離m') or 9999, x['路段最近m']))
json.dump(out, open(D + 'sinyi_rent_cands.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
in300 = [x for x in out if (x.get('距離m') or 999) <= 300]
print('信義租路段候選', len(out), '其中門牌/巷定位≤300m', len(in300))
for x in out[:12]: print(x.get('距離m'), x['定位'], x['路段最近m'], x['月租'], x.get('地址(詳情)') or x['地址(池)'])
