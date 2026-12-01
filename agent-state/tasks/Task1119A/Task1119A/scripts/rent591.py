import json, os, re, requests, math, statistics as st
D=os.path.expanduser('~/Task1119A/data')
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
ids=['22282538','22338953','22282659','22229980','22373071','22293924']
s=requests.Session(); s.headers.update({'User-Agent':UA})
for i in ids:
    try:
        r=s.get(f'https://rent.591.com.tw/{i}', timeout=25); t=r.text
        m=re.search(r'"price":"?(\d+)"?', t) or re.search(r'(\d+)\s*萬/月', t)
        price=re.search(r'contentTitle[^<]*?(\d[\d,]*)\s*<', t)
        p2=re.findall(r'"price":"(\d+)"', t)
        addr=re.search(r'"address":"([^"]+)"', t)
        typ=re.search(r'物件類型[^<]*<[^>]*>([^<]+)<', t)
        print(i, p2[:3], (addr.group(1) if addr else '')[:28], (typ.group(1) if typ else '')[:16])
    except Exception as e:
        print(i, 'ERR', str(e)[:50])
