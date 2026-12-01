# 疑似同實體：pin距離＋欄位比對（報告內對帳）
import json, os, math

B = os.path.expanduser('~/Task5B/data/t5b')
sel = {str(y['id']): y for y in json.load(open(B + '/sel5b.json'))}

def dist(a, b):
    if not (a.get('lat') and b.get('lat')):
        return None
    dy = (a['lat'] - b['lat']) * 111000
    dx = (a['lng'] - b['lng']) * 111000 * math.cos(math.radians(a['lat']))
    return round(math.hypot(dx, dy))

groups = [
    ['20936483', '21090842', '21182369'],
    ['20907550', '21050262'],
    ['20949751', '20953458'],
]
for g in groups:
    print('\n===', ' vs '.join(g))
    for i in g:
        x = sel.get(i)
        if not x:
            print(f'  {i}: 不在sel5b')
            continue
        print(f"  {i}: {x['price']:,.0f}萬 qz={x['qz']} 樓={x.get('floor')} 齡={x.get('age')} 坪型={x.get('shape')} elev={x.get('elev')} pin=({x.get('lat')},{x.get('lng')}) addr={x.get('addr')} 標={(x.get('title') or '')[:26]!r}")
    for a in range(len(g)):
        for b in range(a + 1, len(g)):
            x, y = sel.get(g[a]), sel.get(g[b])
            if x and y:
                print(f"    {g[a]}~{g[b]} pin距: {dist(x, y)} m")
