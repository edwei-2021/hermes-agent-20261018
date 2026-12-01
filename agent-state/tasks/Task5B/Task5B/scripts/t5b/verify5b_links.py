from pypdf import PdfReader
import re
r = PdfReader('/home/kevin/HousePurchase/任務5B-台北市-第三區域-一般14+電梯19件-2026-11-12.pdf')
urls = []
for p in r.pages:
    if '/Annots' in p:
        for a in p['/Annots']:
            u = a.get_object().get('/A', {}).get('/URI')
            if u:
                urls.append(str(u))
sale = [u for u in urls if 'sale.591.com.tw/home/house/detail/2/' in u]
room = [u for u in urls if 'room/detail' in u]
print('total links:', len(urls), '| sale 售屋格式:', len(sale), '| 殘留 room 格式:', len(room))
print('sample:', sale[0] if sale else None)
print('20817228 link:', [u for u in urls if '20817228' in u])
