from pypdf import PdfReader
import re, json, os
r = PdfReader('/home/kevin/HousePurchase/任務5B-台北市-第三區域-一般14+電梯19件-2026-11-12.pdf')
print('pages:', len(r.pages))
t = ''.join(p.extract_text() or '' for p in r.pages)
print('第一章:', '第一章' in t, '| 第二章電梯:', '第二章｜電梯' in t, '| 第三章法拍章:', '第三章｜法拍' in t)
print('實價行:', t.count('附近實價登錄'), '| 租金行:', t.count('租金參考'), '| 都更行:', len(re.findall('都更查核 [A-E]', t)))
print('Band 數:', len(re.findall(r'Band \d+', t)))
sel = json.load(open(os.path.expanduser('~/Task5B/data/t5b/sel5b.json')))
ids = {str(x['id']) for x in sel}
found = set(re.findall(r'5B-(\d{8})', t))
print('46件全在PDF:', ids <= found, '| 多出的5B ID:', sorted(found - ids)[:8])
