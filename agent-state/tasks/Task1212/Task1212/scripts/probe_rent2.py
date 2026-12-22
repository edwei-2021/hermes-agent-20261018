import json, urllib.request, urllib.parse
H={'User-Agent':'Mozilla/5.0','Referer':'https://rent.591.com.tw/','Accept':'application/json'}
tries = [
 ('https://bff-rent.591.com.tw/v1/web/room/list', {'region':4,'type':5,'page':1,'limit':20}),
 ('https://bff-rent.591.com.tw/v1/web/room/list', {'regionid':4,'type':5,'firstRow':1,'lastRow':20,'shType':'list'}),
 ('https://rent.591.com.tw/rest/rent/list?region=4&type=5&row=20&firstRow=1', {}),
]
for url, p in tries:
    full = url + ('&' + urllib.parse.urlencode(p) if p and '?' in url else ('?' + urllib.parse.urlencode(p) if p else ''))
    try:
        raw = urllib.request.urlopen(urllib.request.Request(full, headers=H), timeout=15).read().decode()
        print('OK', full[:80], 'len', len(raw))
        print(raw[:500])
        break
    except Exception as e:
        print('FAIL', full[:80], str(e)[:60])
