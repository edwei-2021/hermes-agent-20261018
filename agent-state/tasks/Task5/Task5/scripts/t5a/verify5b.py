# 驗證產權覆核版 PDF：四章齊全、瑕疵件不在主清單章、連結與帶數
from pypdf import PdfReader
import re
r = PdfReader('/home/kevin/HousePurchase/任務5A-台北市-三區域公寓-產權覆核版-141件-2026-11-10.pdf')
txt = ''.join((p.extract_text() or '') for p in r.pages)
print('頁數', len(r.pages))
print('四章:', all(s in txt for s in ('第一章｜主清單（141 件）', '第二章｜法拍進行中（1 件）', '第三章｜查證清單（57 件）', '附錄｜排除清單（59 件）')))
print('591連結數:', txt.count('591 開啟'))
# 主清單章與查證章切分：確認被點名件只出現在附錄
i_main = txt.find('第二章')
i_ex = txt.find('附錄｜')
main_txt = txt[:i_main]
print('點名件在主清單章?', [(i, i in main_txt) for i in ('21106216', '21164085', '21067253', '21020265', '20996018')])
print('附錄含之:', [(i, i in txt[i_ex:]) for i in ('21106216', '21164085', '21067253', '21020265', '20996018')])
print('Band數:', len(re.findall(r'Band \d+（', txt)), '| 每坪土地列:', txt.count('每坪土地'))
