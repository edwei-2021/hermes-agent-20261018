# 抓 type-8 原始記錄（str/int 雙比）dump 全欄位
import requests, json
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
found = 0
for pr in ('0_600', '600_1200', '2400_3000'):
    for off in (0, 66, 132):
        p = {'type': 2, 'category': 1, 'regionid': 1, 'price': pr, 'firstRow': off, 'shType': 'list', 'sort': 1}
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/list', params=p, headers=H, timeout=25).json()
        for t in (j.get('data', {}).get('house_list') or []):
            if str(t.get('type')) == '8':
                found += 1
                print('---', pr, off)
                print(json.dumps(t, ensure_ascii=False)[:600])
                if found >= 4:
                    raise SystemExit
