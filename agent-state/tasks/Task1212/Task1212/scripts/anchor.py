import json, urllib.request, urllib.parse, time
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
def get(url, data=None, tries=2, to=25):
    last=None
    for i in range(tries):
        try:
            req=urllib.request.Request(url, headers=H, data=data)
            return urllib.request.urlopen(req, timeout=to).read().decode('utf-8','replace')
        except Exception as e:
            last=e; time.sleep(2+2*i)
    print('  FAIL', str(last)[:80]); return None

ADDR='水田街206巷47號 新竹市北區'
# 1) Nominatim
print('=== 1 Nominatim ===')
q=urllib.parse.quote('新竹市北區水田街206巷47號')
r=get('https://nominatim.openstreetmap.org/search?format=json&limit=3&countrycodes=tw&addressdetails=1&q='+q)
if r:
    for x in json.loads(r)[:3]:
        print('  ',x['lat'],x['lon'],'|',x.get('display_name','')[:70])

# 2) 591 明細取 pin（5 件水田街）
print('=== 2 591 掛牌 pin ===')
ids=[21120203,21171641,21391199,21170645,21382586]
import re
for i in ids:
    html=get(f'https://sale.591.com.tw/home/house/detail/2/{i}.html')
    if not html: continue
    m=re.search(r'"latitude":\s*([\d.]+)', html) or re.search(r'lat["\']?\s*[:=]\s*[\"]?([\d.]+)', html)
    n=re.search(r'"longitude":\s*([\d.]+)', html) or re.search(r'lng["\']?\s*[:=]\s*[\"]?([\d.]+)', html)
    ad=re.search(r'地段|水田街[^<"]{0,30}', html)
    addr=re.search(r'新竹市[^<"]{2,40}?號', html)
    if m and n: print('  ',i, m.group(1), n.group(1), '|', (addr.group(0) if addr else '')[:40])
    else: print('  ',i,'pin?  lat hit=',bool(m),'|', (addr.group(0) if addr else 'no addr')[:40])
    time.sleep(1.2)
