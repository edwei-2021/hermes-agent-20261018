# 11-13 交付前驗收：編號制、標示、附錄四、章計數與 PDF 實文對帳
import json, os, glob, re, subprocess, sys
B = os.path.expanduser('~/Task5/data/t5a')
PY = glob.glob('/home/kevin/.hermes/tools/python-3.14.7*/bin/python3')[0]
pdf = sorted(glob.glob(os.path.expanduser('~/HousePurchase/任務5A-*11-13-2026-11-13.pdf')))[-1]
code = f'''
import pypdf
r = pypdf.PdfReader(r"{pdf}")
t = "".join(p.extract_text() or "" for p in r.pages)
print("PAGES", len(r.pages))
open("{B}/pdf_text_1113.txt", "w", encoding="utf-8").write(t)
'''
open('/tmp/_pv1113.py', 'w').write(code)
subprocess.run([PY, '/tmp/_pv1113.py'], check=True)
t = open(B + '/pdf_text_1113.txt', encoding='utf-8').read()

main = json.load(open(B + '/main.json'))
verify = json.load(open(B + '/verify.json'))
sel5 = json.load(open(B + '/sel5.json'))
added = set(map(str, json.load(open(B + '/added_ids_1113.json'))))
dead = {str(e['id']) for e in json.load(open(B + '/gone_in_report_1113.json'))}

def low3(x):
    s = str(x.get('floor') or '')
    m = re.match(r'\s*(\d+)\s*F', s) or re.match(r'\s*(\d+)\s*/', s) or re.match(r'\s*(\d+)\s*樓', s)
    return bool(m) and int(m.group(1)) in (1, 2, 3)

rendered = [x for x in main if not x.get('small')] + verify + sel5
ids_rep = {str(x['id']) for x in rendered}
exp_new = ids_rep & added
exp_low = {str(x['id']) for x in rendered if low3(x)}

fails = []
n_old = len(re.findall(r'5A-\d', t))
if n_old: fails.append(f'殘留舊流水號 5A-xxx: {n_old}')
c_new = t.count('【新增】')
c_low = len(re.findall(r'【[123]樓・低樓層】', t))
if c_new < len(exp_new): fails.append(f'新增標示 {c_new} < 應有 {len(exp_new)}')
if c_low < len(exp_low): fails.append(f'低樓層標示 {c_low} < 應有 {len(exp_low)}')
# 附錄四 = 確認下架 26 件，且這些 id 不得出現在主清單/電梯章區塊
m4 = re.search(r'附錄四｜.*?(\d+) 件', t)
print('附錄四宣告件數:', m4.group(1) if m4 else 'MISSING', '死單實際:', len(dead))
for d in list(dead)[:400]:
    if re.search(rf'{d}【', t):  # 帶標示出現在條目頭
        fails.append(f'死件 {d} 仍出現在條目')
# 主清單/章條目头存在性抽樣（每章 5 件）
import random
random.seed(7)
for grp, name in ((main, 'main'), (verify, 'verify'), (sel5, 'sel5')):
    for x in random.sample(grp, min(5, len(grp))):
        if str(x['id']) not in t:
            fails.append(f'{name} 件 {x["id"]} 不在 PDF')
print('條目統計: 主', len(main), '查證', len(verify), '電梯', len(sel5),
      '| 新增命中', len(exp_new), '| 1-3樓命中', len(exp_low))
print('PDF 標示計數: 新增', c_new, '低樓層', c_low)
print('VERIFY_' + ('OK' if not fails else 'FAIL'))
for f in fails: print(' -', f)
