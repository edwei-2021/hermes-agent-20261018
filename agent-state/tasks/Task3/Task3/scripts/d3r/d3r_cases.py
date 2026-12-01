# 任務3D 重作 步驟4：實價 2km 同型 3 案＋租賃 2km 5 筆（正典池 ks_bld/ks_rent）
# 同時把 d3r_final.json 轉成 PDF 契約欄位（ping/typ）。
import json, os, pickle, math
from datetime import date

B = os.path.expanduser('~/Task3/data/d3r')
GB = os.path.expanduser('~/.hermes/cache/geo_pool')
out = json.load(open(B + '/d3r_final.json'))
for x in out:
    x['ping'] = x.pop('qz')
    x['typ'] = '透天'

def hav2(a, b):
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 6371.0088 * 2 * math.asin(math.sqrt(x))

bld = pickle.load(open(GB + '/ks_bld.pkl', 'rb'))
tt = [b for b in bld if b.get('bt') == '透天厝' and b.get('lat') and b.get('unit')
      and 4 <= b['unit'] <= 150 and b.get('ping') and b['ping'] >= 5]
yl = (date.today().year - 1911 - 3) * 10000
res = {}
for x in out:
    near = [b for b in tt if b['ymd'] >= yl and hav2(x['latlng'], (b['lat'], b['lng'])) <= 2.0]
    near.sort(key=lambda b: -b['ymd'])
    cs = near[:3]
    med = sorted(c['unit'] for c in cs)[len(cs)//2] if cs else None
    res[x['id']] = {'n': len(cs), 'cases': [{'ymd': c['ymd'], 'addr': c['addr'], 'ping': c['ping'],
                                             'unit': round(c['unit'], 2),
                                             'total': round(c['unit'] * c['ping']),
                                             'id': c['id']} for c in cs],
                    'med': round(med, 2) if med else None,
                    'ratio': round(x['unit'] / 10000 / med, 2) if med else None}
json.dump(res, open(B + '/d3r_cases.json', 'w'), ensure_ascii=False)
print('cases ok', sum(1 for v in res.values() if v['n'] == 3), '/', len(res))

rent = pickle.load(open(GB + '/ks_rent.pkl', 'rb'))
rt = [b for b in rent if b.get('bt') == '透天厝' and b.get('lat') and b.get('rent')]
rents = {}
for x in out:
    sel = sorted(((hav2(x['latlng'], (b['lat'], b['lng'])), b) for b in rt
                  if hav2(x['latlng'], (b['lat'], b['lng'])) <= 2.0), key=lambda z: z[0])
    rents[x['id']] = [{'dist': round(d, 2), 'ymd': b['ymd'], 'addr': b['addr'], 'kind': b.get('kind') or '租賃',
                       'rooms': b.get('rooms') or '', 'ping': b['ping'], 'rent': b['rent'],
                       'unit': b['unit'], 'typ': b.get('typ') or '透天厝'} for d, b in sel[:5]]
json.dump(rents, open(B + '/d3r_rents.json', 'w'), ensure_ascii=False)
print('rents ok', sum(1 for v in rents.values() if len(v) == 5), '/', len(rents))
json.dump(out, open(B + '/d3r_final.json', 'w'), ensure_ascii=False, indent=1)
