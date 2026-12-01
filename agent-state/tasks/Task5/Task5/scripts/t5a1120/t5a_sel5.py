# 任務5A v6 定案 v2：final4 + smallaudit2（BFF）→ sel5.json / excl5.json
import json, os, re, collections
B = os.path.expanduser('~/Task5/data/t5a1120')
final4 = json.load(open(B + '/final5.json'))
aud = {}
for fp in (B + '/smallaudit2.jsonl', B + '/smallaudit5.jsonl'):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):
                aud[r['id']] = r
        except Exception:
            pass
CN_R = {'一': 1, '二': 2, '兩': 2, '三': 3, '四': 4, '五': 5, '單': 1}
# 人工複核排除（SERP 比對到法拍案件）
MANUAL_EXCLUDE = {
    21004375: 'SERP 命中金拍案件 115北金職九字第96號（同社區歌林超群大廈8樓之1、16.53坪、2拍流標底價1,404萬）——疑似同件於拍賣程序中，排除出本章',
}
def rlist(s):
    m = re.match(r'\s*([0-9一二兩三四五單])房', str(s or ''))
    if m:
        g = m.group(1)
        return int(g) if g.isdigit() else CN_R.get(g, 0)
    return None
HARD_SHARE = re.compile(r'(出售共有|共有物|應有部分|持分出售|公同共有|分割協議)')
AUC = re.compile(r'(法拍|競拍|法院|查封|強制執行)')
sel, excl = [], []
for x in final4:
    if x['id'] in MANUAL_EXCLUDE:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': MANUAL_EXCLUDE[x['id']]})
        continue
    a = aud.get(x['id'])
    if a is None:
        rl = rlist(x.get('room'))
        if rl == 1:
            excl.append({'id': x['id'], 'addr': x['addr'], 'why': '1房（591 格局欄）——未達 2 房'})
        else:
            excl.append({'id': x['id'], 'addr': x['addr'], 'why': '覆核未完成'})
        continue
    if a.get('status') not in (None, 0):
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': f"上架狀態異常 status={a.get('status')}"})
        continue
    txt = f"{a.get('title','')} {a.get('waddr','')} {a.get('remark','')}"
    shape = a.get('shape') or x.get('shape') or ''
    # 電梯判定
    if '無電梯' in txt:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '文案明示無電梯'})
        continue
    elev = shape in ('電梯大樓', '華廈', '大樓') or '電梯' in txt
    if not elev:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '非電梯建築（公寓且文案無電梯資訊）'})
        continue
    # 產權
    if HARD_SHARE.search(txt):
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '持分/共有出售——非完整產權'})
        continue
    if '持分' in txt:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '文案含「持分」字样——產權需人工複核，暫排除'})
        continue
    if '地上權' in txt:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '地上權'})
        continue
    if AUC.search(f"{a.get('title','')} {a.get('waddr','')}") or re.search(r'(已查封|法院查封|查封中)', str(a.get('remark', ''))):
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '文案含法拍/查封字样（本章限正常銷售）'})
        continue
    if '含車位' in txt or '含車位' in str(a.get('carplace', '')):
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '總價含車位'})
        continue
    # 格局 ≥2 房
    rr = a.get('room')
    rooms_ok = isinstance(rr, int) and 1 < rr < 90
    rooms_bad = isinstance(rr, int) and rr == 1
    if rooms_bad:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '1房——未達 2 房'})
        continue
    if not rooms_ok:
        if re.search(r'(2房|兩房|二房|多房|隔間.{0,6}房)', txt):
            rooms_ok = True
    if not rooms_ok:
        excl.append({'id': x['id'], 'addr': x['addr'], 'why': '格局未達 2 房或無法確認'})
        continue
    y = dict(x)
    y['district'] = x['sec']
    y['latlng'] = [float(x['lat']), float(x['lng'])]
    y['unit'] = round(x['price'] * 10000 / x['qz'])
    y['url'] = f"https://sale.591.com.tw/home/house/detail/2/{x['id']}.html"
    y['title'] = a.get('title', '')
    y['shape_final'] = shape
    y['renting'] = a.get('isrent') == '是'
    y['ur_kw'] = bool(re.search('都更', txt))
    y['car_note'] = '' if str(a.get('carplace')) in ('無', '', 'None') else str(a.get('carplace'))
    if x.get('td'):
        y['td_unit'] = round(x['price'] * 10000 / x['td'])
    sel.append(y)
# 複掛去重（同價+同權狀+同樓層文案+同屋齡）
groups = collections.defaultdict(list)
for y in sel:
    groups[(y['price'], y['qz'], y['floor'], str(y['age']), round(y['lat'], 4), round(y['lng'], 4), tuple(y['zones']))].append(y)
dedup = []
for k, g in groups.items():
    g.sort(key=lambda y: -(y.get('post_days') or 0) * 0 - 0 or 0)
    g.sort(key=lambda y: y.get('post_days') if isinstance(y.get('post_days'), int) else 9999)
    keep = g[0]
    dedup.append(keep)
    for d in g[1:]:
        excl.append({'id': d['id'], 'addr': d['addr'], 'why': f"疑似複掛去重（保留 5A-{keep['id']}）"})
sel = dedup
# 二層去重：同社區＋同樓層＋同價＋同格局（1位小數）→ 視為複掛
g2 = collections.defaultdict(list)
for y in sel:
    if y.get('name'):
        g2[(y['price'], round(y['qz'], 1), y['floor'], y['name'])].append(y)
keep_ids = set()
for k, gg in g2.items():
    if len(gg) > 1:
        gg.sort(key=lambda z: z['id'])
        for d in gg[1:]:
            excl.append({'id': d['id'], 'addr': d['addr'],
                         'why': f"疑似複掛（同社區「{k[3]}」同層同價同格局，保留 5A-{gg[0]['id']}）"})
            keep_ids.add(d['id'])
sel = [y for y in sel if y['id'] not in keep_ids]
# 章節內獨立分帶（每坪差 3 萬連鎖；帶內總價）
sel.sort(key=lambda x: x['unit'])
band, last = 0, None
for x in sel:
    if last is None or x['unit'] - last > 30000:
        band += 1
        last = x['unit']
    x['band'] = band
rk = collections.Counter()
order = sorted(sel, key=lambda x: (x['band'], x['price']))
for x in order:
    rk[x['band']] += 1
    x['band_rank'] = rk[x['band']]
json.dump(sel, open(B + '/sel5.json', 'w'), ensure_ascii=False, indent=1)
json.dump(excl, open(B + '/excl5.json', 'w'), ensure_ascii=False, indent=1)
print('sel5:', len(sel), 'excl5:', len(excl))
print('zones:', collections.Counter(z for x in sel for z in x['zones']))
print('shape:', collections.Counter(x.get('shape_final') for x in sel))
print('bands:', band, 'renting:', sum(1 for x in sel if x.get('renting')), 'ur_kw:', sum(1 for x in sel if x.get('ur_kw')))
for x in order[:8]:
    print(x['id'], x['price'], x['qz'], x.get('shape_final'), x['floor'], x['zones'], x['title'][:20])
print('排除統計:', collections.Counter(e['why'][:14] for e in excl).most_common(10))
