# 在租屋列表 HTML 裡找掛牌 id 藏身處
import re
h = open('/tmp/rl.html', encoding='utf-8', errors='ignore').read()
print('len', len(h))
for pat, lab in [(r'window\.__[A-Z_]+', 'window vars'), (r'"houseSeq":\d+', 'houseSeq'),
                 (r'"id":"?\d{6,}', 'id field'), (r'URL:"[^"]+detail[^"]*"', 'URL detail')]:
    f = re.findall(pat, h)
    print(lab, len(f), f[:3])
# 找「套房」附近 200 字看結構
i = h.find('獨立套房')
print('CTX1:', h[i-250:i+120].replace('\n', ' ') if i > 0 else 'none')
i2 = h.find('獨立套房', i + 100)
print('CTX2:', h[i2-200:i2+80].replace('\n', ' ') if i2 > 0 else 'none')
