# 同件群組正典判定：BFF detail 取 project_name/house_num/posttime（重試避限流）
import json, os, time, requests

B = os.path.expanduser('~/Task5B/data/t5b')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
IDS = ['20907550', '21050262',
       '21017403', '21081077', '20908997', '21223689',
       '20936483', '21090842', '21182369', '25132474',
       '21225066', '21001046',
       '20896850', '20920885', '20895160', '21067008',
       '20914480', '21061405',
       '20949751', '20953458',
       '20965211', '20996884',
       '21193234', '21217495',
       '20930594', '21193284']
out = {}
for tid in IDS:
    for attempt in range(3):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': tid}, headers=H, timeout=15).json()
            w = j.get('ware') or {}
            if w.get('price'):
                out[tid] = {'price': w.get('price'), 'posttime': w.get('posttime'),
                            'waddr': w.get('address'), 'company': (j.get('company') or {}).get('company_name'),
                            'title': (w.get('title') or '').strip()[:28]}
                break
        except Exception:
            pass
        time.sleep(2 + attempt * 3)
    else:
        out[tid] = {'price': None}
    time.sleep(1.3)
json.dump(out, open(B + '/dup_canon.json', 'w'), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, json.dumps(v, ensure_ascii=False))
