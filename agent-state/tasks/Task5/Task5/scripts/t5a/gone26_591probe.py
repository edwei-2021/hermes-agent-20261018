# 抽檢下架件 591 sale 頁狀態
import re, requests, time
ids = ['20948460', '21006331', '20991902']
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
for i in ids:
    for url in (f'https://sale.591.com.tw/home/list/detail/{i}', f'https://m.591.com.tw/v2/sale/{i}'):
        try:
            r = requests.get(url, headers=H, timeout=20)
            t = r.text
            mark = [k for k in ('此物件已下架', '已下架', '物件不存在', '已售出', 'sold') if k in t]
            print(i, url.split('/')[2], r.status_code, 'rURL=', r.url[:70], '標記:', mark or '無')
        except Exception as e:
            print(i, 'ERR', e)
    time.sleep(2)
