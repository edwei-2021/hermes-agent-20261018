# 抽樣看為何 591 地址没命中門牌級
import json, os
from doorlib import DoorDB, parse_addr
B = os.path.expanduser('~/.hermes/cache/scratch/tsmc5')
new = json.load(open(f'{B}/targets3a.json'))
G = DoorDB()
n = 0
for city in ['台南市', '高雄市']:
    for grp in ('profit30', 'tsmc10'):
        for t in new[city][grp]:
            if t.get('geo_src') != '591定位':
                continue
            a = t.get('addr') or ''
            r = G.geo(a if a.startswith(city) else city + t['district'] + a)
            print(f"{city}{t['district']} addr=[{a}] parse={parse_addr(a if a.startswith(city) else city + t['district'] + a)} -> {r}")
            n += 1
            if n >= 14: raise SystemExit
