# 找租屋列表 SSR 中的物件 id 格式
import re, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
h = open('/tmp/rl.html', encoding='utf-8', errors='ignore').read()
pats = {
    'rent-detail-': r'rent-detail-(\d{6,})',
    'rentid': r'rentid[=%":/]+(\d{6,})',
    'detail/': r'rent\.591\.com\.tw/detail[^0-9]{0,20}(\d{6,})',
    'houseNo': r'"houseNo":(\d+)',
    'houseid': r'"houseid":(\d+)',
}
for k, p in pats.items():
    print(k, len(set(re.findall(p, h))), list(set(re.findall(p, h)))[:4])
m = re.search(r'"itemListElement":\[(.*?)\]', h, re.S)
print('LD sample:', m.group(1)[:400] if m else 'NONE')
