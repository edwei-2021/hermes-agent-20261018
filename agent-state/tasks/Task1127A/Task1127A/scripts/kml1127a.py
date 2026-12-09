# 1127A KML 產生器：銷售公寓＋套房出租分開兩檔
# 每筆＝原有報告資訊＋每坪單價＋每坪單價排行（1＝每坪最低）；座標一律物件實際 pin
import sys, os, json, time, html, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *

D = os.path.expanduser('~/Task1127A/data/')
CENTER = (25.056948, 121.540387)

def ld(f, default=None):
    try:
        return json.load(open(D + f, encoding='utf-8'))
    except Exception:
        return default if default is not None else []

def jl(f):
    out = []
    try:
        for ln in open(D + f, encoding='utf-8'):
            try: out.append(json.loads(ln))
            except Exception: pass
    except FileNotFoundError:
        pass
    return out

def jl2(path):
    out = []
    try:
        for ln in open(path, encoding='utf-8'):
            try: out.append(json.loads(ln))
            except Exception: pass
    except FileNotFoundError:
        pass
    return out

# ── pin 表 ──
pin_sale, pin_rent, geo = {}, {}, {}
for r in jl('pin_591.jsonl'):
    if r.get('lat') and r.get('lng'): pin_sale[str(r['id'])] = (float(r['lat']), float(r['lng']))
for r in jl('nopin_591_sale.jsonl'):
    if r.get('lat') and r.get('lng'): pin_sale.setdefault(str(r['id']), (float(r['lat']), float(r['lng'])))
for r in jl('sy_sale_detail.jsonl'):
    if r.get('lat') and r.get('lng'): pin_sale['SY:' + str(r['code'])] = (float(r['lat']), float(r['lng']))
# 種子快取（Task5 舊池，只讀）
for r in jl2('/home/kevin/Task5/data/t5a4/sy_detail_v2.jsonl'):
    if r.get('lat') and r.get('lng'): pin_sale.setdefault('SY:' + str(r['code']), (float(r['lat']), float(r['lng'])))
for r in jl2('/home/kevin/Task5/data/t5a4/sy_rent_detail_v2.jsonl'):
    if r.get('lat') and r.get('lng'): pin_rent.setdefault('SY:' + str(r['code']), (float(r['lat']), float(r['lng'])))
for r in jl('rent_pins.jsonl'):
    if r.get('lat') and r.get('lng'): pin_rent[str(r['id'])] = (float(r['lat']), float(r['lng']))
# 種子快取（Task5 舊池，只讀）
for f_ in ('/home/kevin/Task5/data/t5a4c/rent3k_pins.jsonl',):
    for r in jl2(f_):
        if r.get('lat') and r.get('lng'): pin_rent.setdefault(str(r['id']), (float(r['lat']), float(r['lng'])))
try:
    for k, v in json.load(open('/home/kevin/Task5/data/t5a4/pin_cache.json')).items():
        if isinstance(v, (list, tuple)) and v[0]: pin_sale.setdefault(str(k), (float(v[0]), float(v[1])))
except FileNotFoundError:
    pass
try:
    for q, v in json.load(open('/home/kevin/Task5/data/t5a4c/geo3k_cache.json')).items():
        if isinstance(v, (list, tuple)) and len(v) >= 2 and v[0]: geo.setdefault(q, (float(v[0]), float(v[1])))
except FileNotFoundError:
    pass
for r in jl('geo_nom.jsonl'):
    q, rr = r.get('q'), r.get('r')
    if q and rr and len(rr) >= 2 and rr[0]: geo[q] = (float(rr[0]), float(rr[1]))

def geofallback(addr):
    a = (addr or '').strip()
    for k in (a, a.replace('臺北市', '').replace('台北市', '').replace('臺北市', ''), a.replace('台北市', '')):
        if k in geo: return geo[k]
    for q, v in geo.items():
        if q and a and (q.endswith(a) or a.endswith(q)): return v
    return None

# ── 銷售（同 report1127a 口徑：1km、2-4樓、下架剔除） ──
RKM, FLOORS = 1000, (2, 3, 4)
def in_r(r):
    d = r.get('距離m'); return isinstance(d, (int, float)) and d <= RKM
def fl_ok(r):
    m = re.match(r'^\s*(\d+)', str(r.get('樓層') or ''))
    return bool(m) and int(m.group(1)) in FLOORS

sale591 = ld('sale_591.json')
for _r in sale591:
    if _r.get('id'): _r['url'] = f"https://sale.591.com.tw/home/house/detail/2/{_r['id']}.html"
_det = {str(d.get('id')): d for d in jl('det_591.jsonl')}
sale591 = [r for r in sale591 if not (_det.get(str(r.get('id'))) or {}).get('qztry')
           or (_det.get(str(r.get('id'))) or {}).get('addr') or (_det.get(str(r.get('id'))) or {}).get('qz')]
saleSY = ld('sale_sinyi.json'); saleYC = ld('sale_yungcing.json'); salePTT = ld('sale_ptt.json')
sale591 = [r for r in sale591 if in_r(r) and fl_ok(r)]
saleSY = [r for r in saleSY if in_r(r) and fl_ok(r)]
saleYC = [r for r in saleYC if in_r(r) and fl_ok(r)]
salePTT = [r for r in salePTT if in_r(r)]

# ── 出租套房（1km、僅套房） ──
rent591 = [r for r in ld('rent_591.json') if in_r(r) and '套房' in str(r.get('型態') or '')]
rentSY = [r for r in ld('rent_sinyi.json') if in_r(r) and '套房' in str(r.get('型態') or '')]

# Ed 11-29：建物形態（pins shape 欄）＋樓層回填（rent_floor.jsonl）；公寓/透厝 5樓以上標 (>4)
shape_map, floor_map = {}, {}
for rr in jl('rent_pins.jsonl'):
    if rr.get('shape'): shape_map[str(rr['id'])] = rr['shape']
for rr in jl2('/home/kevin/Task5/data/t5a4c/rent3k_pins.jsonl'):
    if rr.get('shape'): shape_map.setdefault(str(rr['id']), rr['shape'])
for rr in jl('rent_floor.jsonl'):
    if rr.get('floor'): floor_map[str(rr['id'])] = rr['floor']
for r in rent591 + rentSY:
    k = str(r.get('id') or r.get('code'))
    r['建物形態'] = r.get('建物形態') or shape_map.get(k) or ''
    if not r.get('樓層'): r['樓層'] = floor_map.get(k, '')

def up5(r):
    m = re.match(r'^\s*(\d+)', str(r.get('樓層') or ''))
    return bool(m) and int(m.group(1)) >= 5 and r.get('建物形態') in ('公寓', '透天厝')

def per_of(r, pgkey):
    pg = r.get(pgkey) or r.get('列表坪')
    try:
        return round(float(r['總價萬']) / float(pg), 1) if r.get('總價萬') and pg else None
    except Exception:
        return None

def build_sale():
    rows = []
    for src, arr, pg in (('591', sale591, '權狀坪'), ('信義', saleSY, '權狀坪'), ('永慶', saleYC, '建坪'), ('PTT', salePTT, '坪')):
        for r in arr:
            pid = str(r.get('id') or ('SY:' + str(r.get('code')) if r.get('code') else ''))
            xy = pin_sale.get(pid) or geofallback(r.get('地址'))
            per = r.get('每坪單價') or per_of(r, pg)
            rows.append({'src': src, 'r': r, 'xy': xy, 'per': per, 'pg': r.get(pg) or r.get('列表坪')})
    rank = sorted([x for x in rows if x['per']], key=lambda x: (x['per'], x['r'].get('距離m') or 9e9))
    for i, x in enumerate(rank, 1):
        x['rank'] = i
    return rows, len(rank)

def build_rent():
    rows = []
    for src, arr in (('591', rent591), ('信義', rentSY)):
        for r in arr:
            xy = pin_rent.get(str(r.get('id') or r.get('code'))) or geofallback(r.get('地址'))
            per = r.get('每坪')
            if not per:
                try: per = round(float(r['月租']) / float(r['坪'])) if r.get('月租') and r.get('坪') else None
                except Exception: per = None
            rows.append({'src': src, 'r': r, 'xy': xy, 'per': per})
    rank = sorted([x for x in rows if x.get('per')], key=lambda x: (x['per'], x['r'].get('距離m') or 9e9))
    for i, x in enumerate(rank, 1):
        x['rank'] = i
    return rows, len(rank)

def esc(s): return html.escape(str(s), quote=False)

ICON_NUM = 'http://maps.google.com/mapfiles/kml/paddle/%d.png'
ICONS = {'top': 'http://maps.google.com/mapfiles/kml/paddle/grn-blank.png',
         'mid': 'http://maps.google.com/mapfiles/kml/paddle/ylw-blank.png',
         'bot': 'http://maps.google.com/mapfiles/kml/paddle/red-blank.png'}

BAL = '<BalloonStyle><text>$[description]</text></BalloonStyle>'

def style_block(n):
    s = ''
    if n > 0:
        s += '<Style id="ranktop"><IconStyle><Icon><href>%s</href></Icon></IconStyle>%s</Style>' % (ICONS['top'], BAL)
        s += '<Style id="rankmid"><IconStyle><Icon><href>%s</href></Icon></IconStyle>%s</Style>' % (ICONS['mid'], BAL)
        s += '<Style id="rankbot"><IconStyle><Icon><href>%s</href></Icon></IconStyle>%s</Style>' % (ICONS['bot'], BAL)
    s += '<Style id="center"><IconStyle><scale>1.3</scale><Icon><href>http://maps.google.com/mapfiles/kml/paddle/blu-circle.png</href></Icon></IconStyle></Style>'
    s += '<Style id="lvr"><IconStyle><Icon><href>http://maps.google.com/mapfiles/kml/shapes/money.png</href></Icon></IconStyle>%s</Style>' % BAL
    return s

def pick_style(rank, n):
    if rank is None: return 'rankbot'
    if rank <= 10 and rank <= 10: return 'n%d' % rank if rank <= 10 and os.getenv('NUM') else 'ranktop'
    if rank <= n // 3: return 'ranktop'
    if rank <= 2 * n // 3: return 'rankmid'
    return 'rankbot'

def rank_num_style(n):
    s = ''
    for i in range(1, 11):
        s += '<Style id="n%d"><IconStyle><Icon><href>%s</href></Icon></IconStyle>%s</Style>' % (i, ICON_NUM % i, BAL)
    return s

def placemark_sale(x, n):
    r = x['r']
    st = ('n%d' % x['rank']) if x.get('rank') and x['rank'] <= 10 else pick_style(x.get('rank'), n)
    rk = ('#%s／%d（每坪單價排行，1＝最低）' % (x['rank'], n)) if x.get('rank') else '無法排（缺坪數或總價）'
    desc = ('來源：%s｜ID：%s<br>地址：%s<br>總價：%s萬｜%s：%s坪｜每坪單價：%s萬/坪<br>每坪單價排行：%s<br>'
            '樓層：%s｜屋齡：%s｜距中心：%sm<br>%s') % (
        esc(x['src']), esc(r.get('id') or r.get('code')), esc(r.get('地址')), esc(r.get('總價萬') or '?'),
        '權狀坪' if x['src'] in ('591', '信義') else '建坪/坪', esc(x.get('pg') or '?'),
        esc(x['per'] if x['per'] else '?'), rk, esc(r.get('樓層') or '?'), esc(r.get('屋齡') or '?'),
        esc(r.get('距離m')),
        ('格局：%s<br>' % esc(r['格局'])) if r.get('格局') else '')
    if r.get('上架'): desc += '上架日：%s<br>' % esc(r['上架'])
    if r.get('url'): desc += '連結：<a href="%s">%s</a>' % (esc(r['url']), esc(r['url']))
    name = '#%s %s萬' % (x.get('rank') or '?', r.get('總價萬') or '?')
    return '<Placemark><name>%s</name><description><![CDATA[%s]]></description><styleUrl>#%s</styleUrl>' \
           '<Point><coordinates>%s,%s,0</coordinates></Point></Placemark>' % (
               esc(name), desc, st, x['xy'][1], x['xy'][0])

def placemark_rent(x, n):
    r = x['r']
    st = ('n%d' % x['rank']) if x.get('rank') and x['rank'] <= 10 else pick_style(x.get('rank'), n)
    rk = ('#%s／%d（每坪月租排行，1＝最低）' % (x['rank'], n)) if x.get('rank') else '無法排（缺坪數或租金）'
    hi = '(>4)' if up5(r) else ''
    desc = ('來源：%s｜ID：%s<br>地址：%s<br>月租：%s元｜%s坪｜每坪月租：%s元/坪<br>每坪月租排行：%s<br>'
            '型態：%s｜樓層：%s｜距中心：%sm<br>%s') % (
        esc(x['src']), esc(r.get('id') or r.get('code')), esc(r.get('地址')), esc(r.get('月租')),
        esc(r.get('坪') or '?'), esc(x.get('per') or '?'), rk,
        esc((r.get('型態') or '') + (('·' + r['建物形態']) if r.get('建物形態') else '')),
        esc(r.get('樓層') or '?') + hi, esc(r.get('距離m')),
        ('格局：%s<br>' % esc(r['格局'])) if r.get('格局') else '')
    if r.get('url'): desc += '連結：<a href="%s">%s</a>' % (esc(r['url']), esc(r['url']))
    name = '#%s %s元%s' % (x.get('rank') or '?', r.get('月租') or '?', hi)
    return '<Placemark><name>%s</name><description><![CDATA[%s]]></description><styleUrl>#%s</styleUrl>' \
           '<Point><coordinates>%s,%s,0</coordinates></Point></Placemark>' % (
               esc(name), desc, st, x['xy'][1], x['xy'][0])

def placemark_lvr(x):
    desc = ('實價登錄（公寓買賣・內政部成屋申報）<br>日期：%s<br>地址：%s<br>樓層：%s（共%s層）<br>'
            '總價：%s萬｜每坪：%s萬/坪<br>格局：%s｜距中心：%sm<br>案號：%s') % (
        esc(x.get('日期')), esc(x.get('地址')), esc(x.get('樓層') or '?'), esc(x.get('總樓層') or '?'),
        esc(x.get('總價萬') or '?'), esc(x.get('每坪萬') or '?'), esc(x.get('格局') or ''),
        esc(x.get('距離m')), esc(x.get('案號')))
    return '<Placemark><name>實價 %s %s萬</name><description><![CDATA[%s]]></description><styleUrl>#lvr</styleUrl>' \
           '<Point><coordinates>%s,%s,0</coordinates></Point></Placemark>' % (
               esc((x.get('日期') or '').replace('/', '.')), esc(x.get('總價萬') or '?'), desc,
               esc(x.get('經度')), esc(x.get('緯度')))

def kml_wrap(name, desc, body, n):
    head = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            '<name>%s</name><description>%s</description>%s%s'
            '<Placemark><name>中心：合江街55巷31號</name><description>OSM驗證座標</description>'
            '<styleUrl>#center</styleUrl><Point><coordinates>%s,%s,0</coordinates></Point></Placemark>'
            ) % (esc(name), esc(desc), style_block(n), rank_num_style(n), CENTER[1], CENTER[0])
    return head + body + '</Document></kml>'

def render(rows, builder, path, name, desc, extra=''):
    n = max([x['rank'] for x in rows if x.get('rank')], default=0)
    nopos = [x for x in rows if not x['xy']]
    placemarks = [builder(x, n) for x in rows if x['xy']]
    open(path, 'w', encoding='utf-8').write(kml_wrap(name, desc, ''.join(placemarks) + extra, n))
    return len(placemarks), len(nopos), n

today = time.strftime('%Y-%m-%d')
sale_rows, sale_n = build_sale()
rent_rows, rent_n = build_rent()
lvra_k = [x for x in ld('lvr_apt_1k.json', []) if x.get('經度')]
lvr_folder = ('<Folder><name>實價登錄・公寓買賣（近1年・1km・%d件）</name>%s</Folder>' % (len(lvra_k), ''.join(placemark_lvr(x) for x in lvra_k))) if lvra_k else ''
fs = os.path.expanduser(f'~/Task1127A/任務1127A-合江街1km-銷售公寓-{today}.kml')
fr = os.path.expanduser(f'~/Task1127A/任務1127A-合江街1km-套房出租-{today}.kml')
c1, m1, n1 = render(sale_rows, placemark_sale, fs, f'任務1127A 銷售公寓（1km・2至4樓）{today}',
                    '每坪單價排行 1＝每坪最低；綠色前1/3、黃色中間、紅色後1/3，1-10名以編號標示；錢幣圖示＝實價登錄公寓買賣（近1年）；資料截至最後掃描日',
                    extra=lvr_folder)
c2, m2, n2 = render(rent_rows, placemark_rent, fr, f'任務1127A 套房出租（1km・≤10坪）{today}',
                    '每坪月租排行 1＝每坪最低；配色同上；資料截至最後掃描日')
print('KML售', c1, '件（可排', n1, '，無座標略過', m1, '）', fs)
print('KML租', c2, '件（可排', n2, '，無座標略過', m2, '）', fr)
print('MEDIA:' + fs)
print('MEDIA:' + fr)
