# 任務5A-4c 報告：合江街55巷31號 3km 內 10 坪以下套房租金（591＋信義，標距離）
import json, os, statistics, time
B = os.path.expanduser('~/Task5/data/t5a4c/')
import sys; sys.path.insert(0, os.path.expanduser('~/Task5/scripts/t5a4b'))
import geolib2 as G
rows = [json.loads(l) for l in open(B + 'rent3k_pins.jsonl', encoding='utf-8')]
seen = {}
for r in rows: seen.setdefault(str(r['id']), r)
rows = [r for r in seen.values() if not r.get('dead') and not r.get('err')]
keep = []
for r in rows:
    if r.get('ping') is None or r['ping'] > 10: continue
    if not r.get('rent'): continue
    if r.get('kind2') and '套房' not in r['kind2']: continue
    if r.get('lat') is None: r['_geotag'] = '路段'; continue
    d = G.dist(r['lat'], r['lng'])
    if d <= 3000:
        r['距離m'] = round(d)
        keep.append(r)
keep.sort(key=lambda x: x['距離m'])
sy = json.load(open(B + 'sy3k.json', encoding='utf-8'))
sy.sort(key=lambda x: x.get('距離m') or 9999)
nopin = [r for r in rows if r.get('ping') is not None and r['ping'] <= 10 and r.get('rent') and r.get('lat') is None]

def band(d):
    return ('500m內' if d <= 500 else '500m-1km' if d <= 1000 else '1-2km' if d <= 2000 else '2-3km')
O = []
def w(s=''): O.append(s)
today = time.strftime('%Y-%m-%d')
w(f'任務5A-4c｜合江街55巷31號（25.056948,121.540387）3公里內・10坪以下套房租金全盤點')
w(f' 查詢日 {today}｜來源：591租屋網（中正/大同/中山/松山/大安/信義 六區 獨立套房＋分租套房 全部在刊登）')
w(f'        ＋信義房屋租屋池（台北市全量套房≤10坪，座標取自有錢掛牌詳情頁地圖 pin）')
w(f' 591：列表抽 {len(seen)} 件 → ≤10坪且有月租、pin 在 3km 內 {len(keep)} 件（另無pin {len(nopin)} 件見附錄）')
w(' 距離＝物件 pin 至中心直線距離；每坪單價＝月租÷坪數。')
w('=' * 62)
w('【速覽】')
allr = [r['rent'] for r in keep]
w(f' 591 共 {len(keep)} 件：月租中位 {int(statistics.median(allr)):,} 元、區間 {min(allr):,}～{max(allr):,} 元')
ind = [r for r in keep if '獨立' in (r.get('kind2') or r.get('kind') or '')]
sha = [r for r in keep if '分租' in (r.get('kind2') or r.get('kind') or '')]
for nm, arr in (('獨立套房', ind), ('分租套房', sha)):
    if arr:
        rr = [x['rent'] for x in arr]
        w(f'  {nm} {len(arr)} 件：中位 {int(statistics.median(rr)):,} 元（{min(rr):,}～{max(rr):,}）')
for bd in ('500m內', '500m-1km', '1-2km', '2-3km'):
    arr = [r['rent'] for r in keep if band(r['距離m']) == bd]
    if arr: w(f'  {bd}：{len(arr)} 件、月租中位 {int(statistics.median(arr)):,} 元')
apt = [r for r in keep if r.get('shape') == '公寓']
if apt: w(f'  其中建物形態＝公寓：{len(apt)} 件（中位 {int(statistics.median([x["rent"] for x in apt])):,} 元）')
w(f' 信義套房（路段近似定位）3km 內 {len(sy)} 件，見貳。')
w('=' * 62)
w(f'壹、591 套房・≤10坪・3km內（{len(keep)} 件，按距離排序）')
for r in keep:
    per = r['rent'] / r['ping'] if r.get('ping') else None
    w(f" {r['距離m']}m｜{r.get('kind2') or r.get('kind')}｜月租 {r['rent']:,} 元｜{r['ping']}坪｜" +
      (f"每坪 {per:,.0f} 元｜" if per else '') +
      f"{r.get('shape') or ''}｜{r.get('layout') or ''}｜" + (f"刊登{r['age_days']}天" if r.get('age_days') else ''))
    w(f"   {r.get('sec')} {r.get('addr') or r.get('addr_txt') or ''}｜https://rent.591.com.tw/rent-detail-{r['id']}.html")
w('=' * 62)
w(f'貳、信義房屋 套房・≤10坪・3km內（{len(sy)} 件；座標＝詳情頁地圖 pin）')
for r in sy:
    w(f" 約{r.get('距離m')}m｜信義 {r['code']}｜月租 {r['price']:,} 元｜{r['ping']}坪｜{r.get('lay') or ''}｜{r.get('floor') or ''}")
    w(f"   {r.get('address')}｜定位:{r.get('how','')}｜{r['url']}")
w('=' * 62)
w('附錄・列表有列坪數但詳情無 pin（無法算距離）：' + (f"{len(nopin)} 件" if nopin else '0 件'))
for r in nopin[:20]:
    w(f" ？｜{r.get('sec')}｜月租 {r['rent']}｜{r['ping']}坪｜https://rent.591.com.tw/rent-detail-{r['id']}.html")
fp = os.path.expanduser(f'~/HousePurchase/任務5A-4c-合江街55巷31號-3公里-10坪內套房租金-{today}.txt')
open(fp, 'w', encoding='utf-8').write('\n'.join(O))
print(fp, len(O), 'lines; 591', len(keep), 'sy', len(sy), 'nopin', len(nopin))
