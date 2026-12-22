import re, urllib.request
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome Safari'}
for url in [
    'https://rent.591.com.tw/list?region=4&type=5',
    'https://rent.591.com.tw/list?regionid=4&type=5&kind=0',
    'https://rent.591.com.tw/',
]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=20)
        html = r.read().decode('utf-8', 'replace')
        ids = re.findall(r'rent-detail[^"\']*?(\d{8,})', html)
        nxt = '__NEXT_DATA__' in html
        print('OK', url, 'status', r.status, 'len', len(html), 'NEXT:', nxt, 'ids:', len(ids), ids[:3])
        if ids:
            open('/home/kevin/Task1212/data/rent_page_sample.html', 'w').write(html)
            print('  saved sample html')
            break
    except Exception as e:
        print('FAIL', url, str(e)[:70])
