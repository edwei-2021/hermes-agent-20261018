#!/usr/bin/env python3
"""任務1212 P1+P2：錨點源匯集＋591 新竹市售盤全池（BFF 分頁）。
口徑（Ed 12-12）：公寓=無電梯、總樓層1-5、≥15坪；中心=水田街206巷47號；半徑1km。
輸出：data/sale_pool.jsonl（全池）、data/anchor_sources.md（錨點候選）。
"""
import json, urllib.request, urllib.parse, time, os, re, sys

D = os.path.expanduser('~/Task1212/data')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
log = lambda *a: print(time.strftime('%H:%M:%S'), *a, flush=True)

def get(url, headers=H, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers, data=data)
            return urllib.request.urlopen(req, timeout=25).read()
        except Exception as e:
            log('  retry', i+1, str(e)[:60]); time.sleep(3 + 3*i)
    raise RuntimeError('fail: ' + url[:90])

# ---------- P2: 591 新竹市 sale 全池 (regionid=4, 住宅 category=1) ----------
pool = {}
fr, total = 1, None
while True:
    p = {'shType':'list','regionid':4,'type':'2','category':'1','sort':'1',
         'firstRow':str(fr),'lastRow':str(fr+19)}
    d = json.loads(get("https://bff-house.591.com.tw/v1/web/sale/list?"+urllib.parse.urlencode(p))
                   )['data']
    total = total or int(d['total'])
    hl = d['house_list']
    if not hl: break
    for it in hl:
        pool[it['houseid']] = it
    fr += 20
    if fr % 200 == 1: log(f'pool {len(pool)}/{total}')
    if fr > total: break
    time.sleep(0.9)
with open(f'{D}/sale_pool.jsonl','w') as f:
    for v in pool.values(): f.write(json.dumps(v,ensure_ascii=False)+'\n')
log(f'P2 done: {len(pool)} 件（宣告 {total}）')

# 水田街相关件（錨點候選）
st = [v for v in pool.values() if '水田' in (v.get('street_name') or '')+(v.get('title') or '')]
with open(f'{D}/sale_shuitian.json','w') as f: json.dump(st, f, ensure_ascii=False, indent=1)
log(f'水田街相关掛牌: {len(st)} 件')

# ---------- P1a: kumi overpass 水田街幾何＋addr 節點 ----------
qq = ('[out:json][timeout:40];'
      '(way["highway"]["name"~"水田"](24.75,120.90,24.87,121.02);'
      'node["addr:street"~"水田"](24.75,120.90,24.87,121.02);'
      'node["name"~"光田"](24.75,120.90,24.87,121.02););out geom 60;')
try:
    r = json.loads(get('https://overpass.kumi.systems/api/interpreter',
                       headers={'User-Agent':'task1212/1.0'},
                       data=('data='+urllib.parse.quote(qq)).encode()))
    json.dump(r, open(f'{D}/osm_shuitian.json','w'))
    log('P1a osm elements:', len(r.get('elements',[])))
except Exception as e:
    log('P1a FAIL', str(e)[:80])
log('P1+P2 complete')
