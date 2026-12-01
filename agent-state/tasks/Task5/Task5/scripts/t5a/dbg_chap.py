# 找出五章標題在 PDF 抽取文字中的實際樣貌
from pypdf import PdfReader
import re
r = PdfReader('/home/kevin/HousePurchase/任務5A-台北市-三區域公寓-130件含小公寓分類-2026-11-10.pdf')
txt = ''.join((p.extract_text() or '') for p in r.pages)
for kw in ('第一章', '第二章', '第三章', '第四章', '附錄｜'):
    for m in re.finditer(kw, txt):
        s = txt[m.start():m.start() + 42].replace('\n', ' ')
        print(repr(s))
        break
