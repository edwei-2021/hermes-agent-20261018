# 驗證 v3：資料更正標記＋編號規則（改用子字串，避免排版斷行誤判）
from pypdf import PdfReader
import os

f = os.path.expanduser('~/HousePurchase/任務3D-高雄市-夢時代近距-透天40年內1800萬-14件-重掃版-2026-11-07.pdf')
t = '\n'.join(p.extract_text() or '' for p in PdfReader(f).pages)
tt = t.replace(' ', '').replace('\n', '')
for k in ('資料更正', '10樓電梯大樓之5樓戶', '12樓樓層電梯華廈', '永久識別號', '自16號起編', '作廢、不重複使用'):
    print(k, k in tt)
print('dup 標註次數:', tt.count('同一物件另有複掛代碼'))
