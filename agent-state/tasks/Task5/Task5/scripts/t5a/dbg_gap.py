# 疑點診斷：① 落差 1998 件是 type 過濾還是漏頁 ② 下架件命中主清單/查證章多少 ③ 新增580件在区域内的有谁
import json, collections
B = '/home/kevin/Task5/data/t5a'
import requests, time
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
# 抽一頁看 type 分布與 total 語意
p = {'type': 2, 'category': 1, 'regionid': 1, 'price': '2400_3000', 'firstRow': 0, 'shType': 'list', 'sort': 1}
j = requests.get('https://bff-house.591.com.tw/v1/web/sale/list', params=p, headers=H, timeout=25).json()
d = j['data']
print('total=', d.get('total'), '本頁筆數=', len(d.get('house_list') or []))
print('type 分布:', collections.Counter(t.get('type') for t in d['house_list']))
print('欄位 total 其他:', {k: d[k] for k in d if k not in ('house_list',)})
