# 1127A PDF 全量重渲染（Ed 12-01：WSL 原無中文字型→舊檔中文空白；已裝 Noto Sans TC 於 ~/.local/share/fonts）
# 直接覆蓋同名同日檔；完成後重建 index.csv
import sys, os, json, time, subprocess, glob, csv, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *

D = os.path.expanduser('~/Task1127A/data/')
ARCH = '/mnt/d/h-data/1127a-archive/'
PDFDIR = ARCH + 'pdf/'
today = time.strftime('%Y-%m-%d')
CHROME = (glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/headless_shell')) +
          glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/chrome')))
ITEMS = json.load(open(D + 'report_items.json', encoding='utf-8'))
stf = D + 'pdf_state.json'
st = json.load(open(stf, encoding='utf-8')) if os.path.exists(stf) else {}

ok = fail = 0
fails = []
for i, (k, v) in enumerate(sorted(ITEMS.items()), 1):
    u = v.get('u') or ''
    if not u.startswith('http'):
        continue
    safe = re.sub(r'[^0-9A-Za-z_-]', '_', k)
    outp = PDFDIR + safe + '__' + today.replace('-', '') + '.pdf'
    done = False
    for a in range(2):
        try:
            subprocess.run([CHROME[0], '--headless', '--disable-gpu', '--no-sandbox',
                            '--virtual-time-budget=9000', '--run-all-compositor-stages-before-draw',
                            '--print-to-pdf=' + outp, '--no-pdf-header-footer', u],
                           capture_output=True, timeout=90)
            if os.path.exists(outp) and os.path.getsize(outp) > 5000:
                e = st.get(k, {})
                st[k] = {'sig': e.get('sig', '%s|%s' % (v.get('p'), v.get('pg'))), 'pdf': outp,
                         'date': today, 'font': 'noto'}
                ok += 1
                done = True
                break
        except Exception as ex:
            print('fail', k, str(ex)[:50], flush=True)
        time.sleep(2)
    if not done:
        fail += 1
        fails.append(k)
    if i % 20 == 0:
        print('rendered %s/%s (ok %s fail %s)' % (i, len(ITEMS), ok, fail), flush=True)
        json.dump(st, open(stf, 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(st, open(stf, 'w', encoding='utf-8'), ensure_ascii=False)

# index.csv 重建
FA = D + 'arch_items.jsonl'
cur = [json.loads(l) for l in open(FA, encoding='utf-8') if json.loads(l)['date'] == today]
with open(ARCH + 'index.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['快照日', '鍵', '來源', '類別', '代號', '掛牌標題', '地址', '價格(萬/元月)', '坪數',
                '樓層', '屋齡', '距中心m', '型態', '格局', '連結', 'PDF檔名', '含完整明細', 'PDF快照日'])
    for x in sorted(cur, key=lambda r: r['key']):
        w.writerow([x['date'], x['key'], x['src'], '銷售' if x['kind'] == 'sale' else '出租',
                    x['id'], x['title'], x['addr'], x['price'], x['ping'], x['floor'], x['age'],
                    x['dist_m'], x['form'], x['layout'], x['url'],
                    os.path.basename((st.get(x['key']) or {}).get('pdf', '')) or x.get('pdf', ''),
                    'Y' if x.get('det') else 'N', st.get(x['key'], {}).get('date', '')])
print('RENDERCOUNT ok %s fail %s %s' % (ok, fail, '、'.join(fails[:10])))
