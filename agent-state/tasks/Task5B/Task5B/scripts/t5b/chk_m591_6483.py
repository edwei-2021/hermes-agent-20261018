# 20936483 存活性最終確認：m.591 頁面內容線索
import requests, re
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
r = requests.get('https://m.591.com.tw/v2/sale/20936483', headers=H, timeout=15)
t = r.text
print('final_url:', r.url)
print('len:', len(t))
print('591售屋網 in body:', '591售屋網' in t)
for w in ['下架', '不存在', 'Sold', '已售']:
    i = t.find(w)
    if i >= 0:
        print(f'{w} @{i}:', t[max(0, i - 60):i + 60].replace('\n', ' '))
m = re.search(r'<title>(.*?)</title>', t)
print('title:', m.group(1)[:80] if m else None)
m2 = re.search(r'泰順街|延吉街|和平|大安區([^<"]{0,18})', t)
print('addr clue:', m2.group(0)[:40] if m2 else None)
