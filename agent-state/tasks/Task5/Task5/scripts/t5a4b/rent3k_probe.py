# 探測 591 租屋列表：JSON-LD 數量、套房篩選參數可行性
import re, requests, json
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
h = open('/tmp/rl.html', encoding='utf-8', errors='ignore').read()
m = re.search(r'"itemListElement":\[(.*?)\]', h, re.S)
if m:
    ids = re.findall(r'rent\.591\.com\.tw/(\d{6,})', m.group(1))
    print('page1 LD ids', len(ids), ids[:4])
links = sorted(set(re.findall(r'href="(/list\?[^"]{0,120})"', h)))
f = [l for l in links if ('type' in l or 'area' in l or 'room' in l)]
print('filter-link samples:')
for l in f[:12]: print('  ', l)
print('all-link sample:', links[:6])
# 試套房篩選候选
for q in ('&type=2', '&types[]=2', '&multiTypeParam=2', '&roomType=1'):
    url = 'https://rent.591.com.tw/list?region=1&section=3&page=1' + q
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=25)
        mm = re.search(r'"itemListElement":\[(.*?)\]', r.text, re.S)
        n = len(re.findall(r'rent\.591\.com\.tw/(\d{6,})', mm.group(1))) if mm else -1
        suite_ratio = r.text.count('套房')
        print(q, r.status_code, len(r.text), 'ids', n, '套房cnt', suite_ratio)
    except Exception as e:
        print(q, 'ERR', str(e)[:60])
