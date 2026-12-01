from pypdf import PdfReader
import re
r = PdfReader('/home/kevin/HousePurchase/任務5B-台北市-第三區域-一般14+電梯19件-2026-11-12.pdf')
t = ''.join(p.extract_text() or '' for p in r.pages)
print('租賃參考(統計):', t.count('月租中位'), '| 無足量:', t.count('附近無足量'))
print('實價 無同型:', t.count('無同型相似成交'))
print('土地列:', t.count('每坪土地'), '| 未列持分:', t.count('未列持分'))
