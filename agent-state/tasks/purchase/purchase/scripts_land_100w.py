#!/usr/bin/env python3
# 全縣市掃法拍土地：三拍/應買、底價<100萬（ToEstate MCP，curl 預設 UA）
import subprocess, json, os, time, sys

OUT = os.path.expanduser('~/purchase/raw_1122L')
os.makedirs(OUT, exist_ok=True)
COUNTIES = ['臺北市','台北市','新北市','桃園市','台中市','台南市','高雄市','新竹市','新竹縣','基隆市',
            '宜蘭縣','苗栗縣','彰化縣','南投縣','雲林縣','嘉義市','嘉義縣','屏東縣','台東縣','花蓮縣',
            '澎湖縣','金門縣','連江縣']

def call(args, tag):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "get_foreclosures", "arguments": args}}
    f = f'{OUT}/{tag}.json'
    r = subprocess.run(['curl', '-sS', '-H', 'Content-Type: application/json',
                        '-H', 'Accept: application/json, text/event-stream',
                        '--data-binary', '@-', '-o', f, 'https://toestate.tw/mcp'],
                       input=json.dumps(body).encode(), capture_output=True, timeout=90)
    if not os.path.exists(f):
        return None
    txt = open(f, encoding='utf-8', errors='ignore').read()
    for line in txt.splitlines():
        if line.startswith('data:'):
            try:
                j = json.loads(line[5:].strip())
                c = j.get('result', {}).get('content') or []
                for it in c:
                    if it.get('type') == 'text':
                        try:
                            return json.loads(it['text'])
                        except Exception:
                            return {'raw': it['text'][:2000]}
            except Exception:
                pass
    return None

all_items = {}
for cy in COUNTIES:
    tag = 'land_' + cy
    if os.path.exists(f'{OUT}/{tag}.parsed.json'):
        continue
    res = call({'county': cy, 'status': 'selling', 'kind': 'land',
                'rounds': '3,4,5+,應買', 'max_price': 1000000,
                'hide_suspect': False, 'sort': 'price', 'limit': 200}, tag)
    n = 0
    if res and 'items' in res:
        items = res['items']
        n = len(items)
        json.dump(res, open(f'{OUT}/{tag}.parsed.json', 'w', encoding='utf-8'), ensure_ascii=False)
        for it in items:
            all_items[it.get('lot_key') or it.get('id')] = it
    print(cy, n, flush=True)
    time.sleep(0.5)

json.dump(all_items, open(f'{OUT}/ALL_land_sub100_r3plus.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL', len(all_items))
