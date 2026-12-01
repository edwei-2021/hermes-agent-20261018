# 全報告46件同實體成對掃描 + 3件存活最終判定
import json, os, re, math, requests

B = os.path.expanduser('~/Task5B/data/t5b')
sel = json.load(open(B + '/sel5b.json'))
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

def dist(a, b):
    dy = (a['lat'] - b['lat']) * 111000
    dx = (a['lng'] - b['lng']) * 111000 * math.cos(math.radians(a['lat']))
    return math.hypot(dx, dy)

print('== 46件兩兩同實體候對（同價＋qz±0.2＋pin<200m）==')
pts = [x for x in sel if x.get('lat')]
for i in range(len(pts)):
    for j in range(i + 1, len(pts)):
        a, b = pts[i], pts[j]
        if abs(a['price'] - b['price']) < 1e-6 and abs(a['qz'] - b['qz']) <= 0.2 and dist(a, b) < 200:
            print(f"  {a['id']} ~ {b['id']}: {a['price']:,.0f}萬 qz={a['qz']}/{b['qz']} pin{round(dist(a,b))}m 樓={a.get('floor')}/{b.get('floor')} {a.get('addr')[:22]} | {(b.get('addr') or '')[:22]}")

print('\n== 存活最終判定（桌面頁已下架文案為準）==')
for tid in ('20935964', '20817228', '20936483', '21090842', '21182369'):
    try:
        r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{tid}.html', headers=H, timeout=15)
        t = r.text
        gone = '房源已下架' in t or '頁面不存在' in t or len(t) < 20000
        print(f'  {tid}: len={len(t)} 下架={gone}')
    except Exception as e:
        print(f'  {tid}: ERR {e}')
