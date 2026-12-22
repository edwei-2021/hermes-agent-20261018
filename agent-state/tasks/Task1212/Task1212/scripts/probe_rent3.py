import json, re, urllib.request
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
url = 'https://rent.591.com.tw/rent-house?region=4&section='
try:
    html = urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=20).read().decode('utf-8', 'replace')
    print('page len', len(html))
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if m:
        d = json.loads(m.group(1))
        s = json.dumps(d, ensure_ascii=False)
        print('NEXT_DATA len', len(s))
        # find api urls
        for api in set(re.findall(r'https://[a-z0-9.\-]+\.591\.com\.tw/[A-Za-z0-9/_.\-]*', s))[:10] if isinstance(set(re.findall(r'https://[a-z0-9.\-]+\.591\.com\.tw/[A-Za-z0-9/_.\-]*', s)), list) else list(set(re.findall(r'https://[a-z0-9.\-]+\.591\.com\.tw/[A-Za-z0-9/_.\-]*', s)))[:10]:
            print(' api:', api)
        # find houseList-ish nodes
        def walk(o, path=''):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.lower() in ('houselist', 'list', 'rooms', 'searchresult') and isinstance(v, list) and v:
                        print(' node', path + '/' + k, 'len', len(v), 'keys', sorted(v[0].keys())[:15] if isinstance(v[0], dict) else type(v[0]))
                    walk(v, path + '/' + k)
            elif isinstance(o, list) and o and len(o) < 300:
                walk(o[0], path + '[0]')
        walk(d)
    else:
        print('無 __NEXT_DATA__')
        ids = re.findall(r'rent-detail-(\d+)\.html', html)
        print('rent-detail ids:', len(ids), ids[:5])
except Exception as e:
    print('FAIL', str(e)[:100])
