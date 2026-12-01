# type=8 到底是什麼物件：看欄位內容判断是否正常銷售住宅（誤殺則必須撿回）
import requests, json, collections
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
p = {'type': 2, 'category': 1, 'regionid': 1, 'price': '2400_3000', 'firstRow': 0, 'shType': 'list', 'sort': 1}
j = requests.get('https://bff-house.591.com.tw/v1/web/sale/list', params=p, headers=H, timeout=25).json()
for t in j['data']['house_list']:
    if t.get('type') == '8':
        print(json.dumps({k: t.get(k) for k in ('houseid', 'title', 'is_newhouse', 'build_purpose',
              'shape_name', 'price', 'address', 'area', 'tag')}, ensure_ascii=False)[:300])
# 全池 v2 撿回 type8 重扫的成本估算：先抽 3 頁不同 band
for pr in ('0_600', '1200_1800'):
    p2 = dict(p, price=pr)
    j2 = requests.get('https://bff-house.591.com.tw/v1/web/sale/list', params=p2, headers=H, timeout=25).json()
    c = collections.Counter(t.get('type') for t in j2['data']['house_list'])
    print(pr, c)
