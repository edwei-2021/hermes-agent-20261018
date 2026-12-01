# 信義房屋師大店頁面 → 找師大路21.77坪物件直接連結
import requests,re
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
r=requests.get('http://www.rakuya.com.tw/store/my/2581',headers=H,timeout=30)
r.encoding='utf-8'
tx=r.text
print('status',r.status_code,'len',len(tx))
for m in re.finditer(r'href="([^"]*(buyhouse|propdetail|/buy/)[^"]*)"[^>]*>',tx):
    u=m.group(1)
    seg=tx[m.end():m.end()+400]
    if '師大' in seg or '金華國中' in seg:
        print(u,'||',re.sub(r'<[^>]+>',' ',seg)[:120].strip())
