# 檢查新坐標品質：geo_src 分布 + B 組 km 新舊對照
import json, os
B = os.path.expanduser('~/.hermes/cache/scratch/tsmc5')
new = json.load(open(f'{B}/targets3a.json'))
old = json.load(open(f'{B}/targets3a.v2bak.json'))
from collections import Counter
for city in ['台南市', '高雄市']:
    c1 = Counter(t.get('geo_src') for t in new[city]['profit30'] + new[city]['tsmc10'])
    print(city, 'geo_src:', dict(c1))
    ob = {t['id']: t for t in old[city]['tsmc10']}
    print(city, 'B組 km 新舊:')
    for t in new[city]['tsmc10']:
        o = ob.get(t['id'])
        d = f" Δ={abs(o['km']-t['km']):.2f}km" if o and o.get('km') is not None and t.get('km') is not None else ''
        print(f"  {t['district']} {(t.get('community') or t['name'])[:12]}: {o['km'] if o else 'NEW'} -> {t['km']}km@{t['km_at']}{d} ratio={t['ratio']} src={t.get('geo_src')}")
    oa = {t['id'] for t in old[city]['profit30']}
    na = [t for t in new[city]['profit30']]
    print(city, 'A組差異:', sum(1 for t in na if t['id'] not in oa), '間換新')
