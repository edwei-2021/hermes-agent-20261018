# 印出 id-ish 匹配的上下文，確認 id 藏法與同列欄位
import re, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
r = requests.get('https://rent.591.com.tw/list?region=1&section=3&kind=2&page=1', headers={'User-Agent': UA}, timeout=25)
h = r.text
for m in list(re.finditer(r'(?:houseNo|seq|id)[^0-9]{0,5}(\d{6,8})', h))[:3]:
    print('>>>', repr(h[m.start() - 90:m.end() + 240]))
print('---count by pat---')
for p in (r'\b2[0-9]{7}\b', r'rent-detail', r'detail\?'):
    print(p, len(re.findall(p, h)))
