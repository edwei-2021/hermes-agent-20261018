# 驗證 v4：五章件數、每件 3+3 對照覆蓋、瑕疵件禁列
from pypdf import PdfReader
import re, json
B = '/home/kevin/Task5/data/t5a'
main = json.load(open(B + '/main.json'))
ver = json.load(open(B + '/verify.json'))
ex = json.load(open(B + '/excluded.json'))
n_small = sum(1 for x in main if x.get('small'))
n_norm = len(main) - n_small
import os, glob
_p = sorted(glob.glob(os.path.expanduser(f'~/HousePurchase/任務5A-台北市-三區域公寓-{len(main)}件含小公寓分類-*.pdf')))[-1]
print('PDF:', _p)
r = PdfReader(_p)
txt = ''.join((p.extract_text() or '') for p in r.pages)
ntxt = txt.replace('\n', '').replace(' ', '').replace('\x00', '')
ok = ('第一章｜一般公寓（權狀≥' not in ntxt and f'18坪，{n_norm}件）' in ntxt
      and f'18坪，{n_small}件）' in ntxt
      and '第三章｜法拍進行中' in ntxt
      and f'第四章｜查證清單（{len(ver)}件）' in ntxt
      and f'附錄｜排除清單（{len(ex)}件）' in ntxt
      and '與任務二交互比對' in ntxt
      and '第一章｜一般公寓（權狀' in ntxt and '第二章｜小公寓（權狀' in ntxt
      and ntxt.index('第二章｜小公寓') < ntxt.index('第三章｜法拍進行中') < ntxt.index('第四章｜查證清單'))
print('頁數', len(r.pages), '| 五章件數一致:', ok, f'({n_norm}/{n_small}/1/{len(ver)}/{len(ex)})')
print('實價登錄區塊:', txt.count('附近實價登錄'), '| 租金參考區塊:', txt.count('租金參考（內政部'))
print('591連結:', txt.count('591 開啟'), '| 應', len(main) + 1 + len(ver))
i_auc = txt.find('第三章｜法拍進行中')
main_txt = txt[:i_auc]
banned = ['21136338', '21017702', '21106216', '21164085', '21067253', '21020265', '21047085']
print('前三章禁列件:', {b: (b + '（591' in main_txt) for b in banned})
print('小公寓土地<3坪剔除件在附錄:', [e['id'] for e in ex if '小公寓' in e['why']])
