# 11-21 交付版 PDF 驗收：逐節/逐欄比對指定格式
from pypdf import PdfReader

P = '/home/kevin/HousePurchase/任務5A_台北市_三區域公寓_一般119_電梯15坪以上194件_信義Ⓢ193_2026-11-21.pdf'
r = PdfReader(P)
full = '\n'.join((pg.extract_text() or '') for pg in r.pages)
out = ['pages %d chars %d' % (len(r.pages), len(full))]
KEYS = ['第一章', '第二章', '第三章', '第四章', '第五章', '第六章',
        '附錄一', '附錄二', '附錄三', '附錄四', '附錄五',
        '附近實價登錄', '附近相似中位', '掛牌比',
        '租金參考', '800m 內分租套房刊登月租中位',
        '（591 開啟）', '都更查核', '地圖定位', '都更案件進度',
        '【新增】', '低樓層', '來源：信義房屋']
for k in KEYS:
    out.append('%4d  %s' % (full.count(k), k))
i = full.find('21183561')
out.append('----21183561----')
out.append(full[i:i + 1150])
open('/home/kevin/Task5/data/t5a1121/verify1121.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('WROTE verify1121.txt', len(out))
