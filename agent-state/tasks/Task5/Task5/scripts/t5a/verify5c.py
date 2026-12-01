# 驗證 v3：章數與清單一致、三複掛件與歷次點名件不在主清單章
from pypdf import PdfReader
import re, json
B = '/home/kevin/Task5/data/t5a'
n_main = len(json.load(open(B + '/main.json')))
n_ver = len(json.load(open(B + '/verify.json')))
n_ex = len(json.load(open(B + '/excluded.json')))
r = PdfReader('/home/kevin/HousePurchase/任務5A-台北市-三區域公寓-產權覆核版-132件-2026-11-10.pdf')
txt = ''.join((p.extract_text() or '') for p in r.pages)
ok_chap = all(f'{c}（{n} 件）' in txt for c, n in
              (('第一章｜主清單', n_main), ('第三章｜查證清單', n_ver), ('附錄｜排除清單', n_ex)))
i_main_end = txt.find('第二章｜法拍進行中')
i_ex = txt.find('附錄｜排除清單')
main_txt = txt[:i_main_end]
banned = ['21136338', '21017702', '21106216', '21164085', '21067253', '21020265', '21047085']
print('頁數', len(r.pages), '| 章件數一致', ok_chap, '| 591連結', txt.count('591 開啟'), '| 應', n_main + 1 + n_ver)
print('主清單章禁列件:', {b: (b + '（591' in main_txt) for b in banned})
print('20958080 保留於主清單:', '20958080（591' in main_txt)
print('附錄收錄點名件:', {b: (b in txt[i_ex:]) for b in ['21136338', '21017702', '21106216', '21164085', '21067253', '21020265']})
