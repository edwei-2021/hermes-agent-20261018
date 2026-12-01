# 補齊列表掃描失敗的頁面（目前已知：信義區 kind=3 p6）
import requests, re, json, time, os
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
B = os.path.expanduser('~/Task5/data/t5a4c')
done = {str(json.loads(l)['id']) for l in open(B + '/rent3k_list.jsonl', encoding='utf-8')}
H = {'User-Agent': UA}
MISS = [('信義區', 7, 3, 6)]
f = open(B + '/rent3k_list.jsonl', 'a', encoding='utf-8')
add = 0
for sec, sid, kind, page in MISS:
    for a in range(6):
        try:
            r = requests.get(f'https://rent.591.com.tw/list?region=1&section={sid}&kind={kind}&page={page}', headers=H, timeout=25)
            h = r.text
            if r.status_code == 200 and len(h) > 150000:
                break
        except Exception: pass
        time.sleep(3 + a * 2)
    else:
        print('STILL FAIL', sec, kind, page); continue
    for c in h.split('<div class="item" data-id="')[1:]:
        mid = re.match(r'(\d{6,8})', c)
        if not mid or mid.group(1) in done: continue
        hid = mid.group(1)
        seg = re.sub(r'<[^>]+>', '|', c[:6000])
        f.write(json.dumps({'id': hid, 'sec': sec, 'kind': {2: '獨立套房', 3: '分租套房'}[kind],
            'rent_txt': None, 'ping': None, 'addr_txt': '', 'layout': '', 'floor': '', 'page': page}, ensure_ascii=False) + '\n')
        done.add(hid); add += 1
f.close()
print('added', add)
