from pypdf import PdfReader
import re, glob, os
pdf = max(glob.glob(os.path.expanduser('~/HousePurchase/任務5B-台北市-第三區域-*.pdf')), key=os.path.getmtime)
r = PdfReader(pdf)
t = ''.join(p.extract_text() or '' for p in r.pages)
vals = [int(v.replace(',', '')) for v in re.findall(r'每坪 ([\d,]+) 元', t)]
print('每坪筆數:', len(vals), '| min:', min(vals), '| max:', max(vals))
print('全大於10萬/坪:', all(v >= 100000 for v in vals))
i = t.find('5B-20935964')
print(t[i:i + 60].replace('\n', ' '))
