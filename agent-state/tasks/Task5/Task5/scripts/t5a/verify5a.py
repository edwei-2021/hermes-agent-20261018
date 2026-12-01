import re
from pypdf import PdfReader
r = PdfReader('/home/kevin/HousePurchase/任務5A-台北市-三區域公寓-3000萬內-261件-2026-11-09.pdf')
t = ''.join(p.extract_text() or '' for p in r.pages)
print('頁數', len(r.pages))
print('591連結數(=件數):', t.count('（591 開啟）'))
print('每坪土地列舉:', t.count('每坪土地'), '| 未列持分:', t.count('未列持分'))
print('持有土地標示:', t.count('持有土地'))
print('實價對照已附:', t.count('附近實價登錄'), '| 無足量:', t.count('無足量同型'), '| 未附:', t.count('對照未附'))
print('租賃參考:', t.count('租賃參考'))
print('帶標題:', sorted(set(int(m) for m in re.findall(r'第(\d+)帶', t))))
print('區域標註 第1區域:', t.count('第1區域'), '第2區域:', t.count('第2區域'), '第3區域:', t.count('第3區域'))
m = re.search(r'每坪土地\s*([\d,]+)\s*元（持有土地\s*([\d.]+)\s*坪）', t)
print('首筆土地例:', m.group(0) if m else None)
