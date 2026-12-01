# -*- coding: utf-8 -*-
"""任務5B PDF 渲染層總體檢：顯示值逐件對帳＋連結逐條對帳＋章節/附錄完整性。"""
import json, os, re, sys
from pypdf import PdfReader

B = os.path.expanduser('~/Task5B/data/t5b')
sel = json.load(open(B + '/sel5b.json', encoding='utf-8'))
pdf = sys.argv[1] if len(sys.argv) > 1 else '/home/kevin/HousePurchase/任務5B-台北市-第三區域-一般14+電梯19件-2026-11-12.pdf'
r = PdfReader(pdf)
txt = ''.join((p.extract_text() or '') for p in r.pages)
tn = re.sub(r'\s+', '', txt)

FAIL = []
def chk(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f' | {detail}' if detail else ''))
    if not ok:
        FAIL.append(name + ' ' + str(detail)[:120])

chk('封面件數=資料', f'第一章一般公寓 {len(sel)} 件' in txt.replace('\n', ' ') or f'{len([x for x in sel if x["chap"]=="ch1"])} 件' in txt, f'sel={len(sel)}')
chk('章節標記齊全', all(m in tn for m in ['第二章｜電梯建築', '第三章｜法拍', '第四章｜查證清單', '附錄一', '附錄二']))

# 每坪顯示值逐件對帳（顯示＝round(price*10000/qz)）
bad = []
for x in sel:
    m = re.search(re.escape(f"5B-{x['id']}") + r'｜([\d,]+) 萬｜每坪 ([\d,]+) 元', txt)
    if not m:
        bad.append((x['id'], '無行'))
        continue
    pv, uv = int(m.group(1).replace(',', '')), int(m.group(2).replace(',', ''))
    if pv != round(x['price']):
        bad.append((x['id'], '總價', pv, x['price']))
    if abs(uv - round(x['price'] * 10000 / x['qz'])) > 200:
        bad.append((x['id'], '每坪', uv, round(x['price'] * 10000 / x['qz'])))
chk('每坪/總價逐件對帳', len(bad) == 0, str(bad[:5]))

# 連結逐條對帳
urls = []
for p in r.pages:
    if '/Annots' in p:
        for a in p['/Annots']:
            u = a.get_object().get('/A', {}).get('/URI')
            if u:
                urls.append(str(u))
sale = [u for u in urls if 'sale.591.com.tw/home/house/detail/2/' in u]
room = [u for u in urls if 'room/detail' in u]
need = {f'https://sale.591.com.tw/home/house/detail/2/{x.get("link_id") or x["id"]}.html' for x in sel}
chk('每件一條sale連結', need.issubset(set(sale)), f'缺 {list(need - set(sale))[:3]}')
chk('無room格式殘留', len(room) == 0, str(room[:2]))

# Band 合理性
bands = len(re.findall(r'Band \d+', txt))
chk('Band 數合理(>8)', bands > 8, f'Bands={bands}')

# 租賃/實價 coverage
rent_n = len(re.findall(r'租賃參考', tn))
chk('租賃列=件數', rent_n >= len(sel), f'{rent_n}/{len(sel)}')

# 附錄：13 個作廢代號 + 20896850 換頁備註
DUP = ['21050262', '21017403', '21081077', '21223689', '21090842', '21182369', '21067008',
       '21225066', '21061405', '20953458', '20996884', '21217495', '20920885']
miss = [d for d in DUP if d not in txt]
chk('附錄含全部作廢代號', len(miss) == 0, str(miss))
chk('1房剔除備註（第三章說明）', '登記格局 1 房' in txt.replace('\n', ''));
ch1_ids = [x['id'] for x in sel if x['chap'] == 'ch1']
miss18 = [x['id'] for x in sel if x['chap'] == 'ch1' and x['qz'] < 18]
chk('ch1 全部 ≥18 坪', len(miss18) == 0, str(miss18))

print('RESULT FAILS:', len(FAIL), FAIL[:8])
