# 1127A 標的存檔器（Ed 12-01：本期報告列出的全部標的一律存快照＋完整欄位，防下架失憶）
# 輸入  data/report_items.json（report1127a.py 本期寫出，鍵＝來源:代號）
# 產出1 資料表（歷史，append-only）  data/arch_items.jsonl —— 每期每鍵一列：
#       掛牌全欄位＋（591售）BFF detail 全 ware＋desc＋（信義）sy detail join＋PTT 正文檔
# 產出2 頁面PDF快照  /mnt/d/h-data/1127a-archive/pdf/<鍵>__<日期>.pdf
#       僅在 sig（價格|坪數）變動時渲染新檔；已下架者保留最後一版、不重渲染
# 產出3 總覽表       /mnt/d/h-data/1127a-archive/index.csv（最新一期，utf-8-sig，Excel 直開）
# 收尾印 COVERAGE 行（快照 x/y、明細 x/y、缺件清單）供 pipeline 回報
import sys, os, json, time, subprocess, glob, csv
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests

D = os.path.expanduser('~/Task1127A/data/')
ARCH = '/mnt/d/h-data/1127a-archive/'
PDFDIR = ARCH + 'pdf/'
today = time.strftime('%Y-%m-%d')
os.makedirs(PDFDIR, exist_ok=True)
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}

try:
    ITEMS = json.load(open(D + 'report_items.json', encoding='utf-8'))
except Exception:
    print('COVERAGE 無 report_items.json，跳過存檔')
    sys.exit(0)
if not ITEMS:
    print('COVERAGE report_items 空，跳過存檔')
    sys.exit(0)

# ── 快取：既有 arch_items.jsonl 取每鍵最新列（復用 ware／判定是否需重抓）──
latest = {}
FA = D + 'arch_items.jsonl'
if os.path.exists(FA):
    for ln in open(FA, encoding='utf-8'):
        try:
            v = json.loads(ln)
            latest[v['key']] = v
        except Exception:
            pass

# 信義 detail join
sy_det = {}
for fn, kind in (('sy_sale_detail.jsonl', 'sale'), ('sy_rent_detail.jsonl', 'rent')):
    try:
        for ln in open(D + fn, encoding='utf-8'):
            try:
                d0 = json.loads(ln)
                c = str(d0.get('code') or '')
                if c:
                    d0['_kind'] = kind
                    sy_det[c] = d0
            except Exception:
                pass
    except FileNotFoundError:
        pass

# ── 1) 591售：BFF detail 全 ware＋desc（sig 變或快取超過6天才重抓）──
new_det = 0
def fetch_591_det(i, kind):
    for attempt in range(3):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/%s/detail?id=%s' % (kind, i),
                             headers=H, timeout=20).json()
            w = j.get('ware') or {}
            if w:
                desc = ''
                try:
                    desc = ((j.get('description') or {}).get('context') or '')[:2000]
                except Exception:
                    pass
                loc = j.get('location') or {}
                return {'ware': w, 'desc': desc, 'lat': loc.get('lat'), 'lng': loc.get('lng')}
            return None
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return 'ERR'

rows = []
det_fail = []
for k, v in ITEMS.items():
    old = latest.get(k) or {}
    sig = '%s|%s' % (v.get('p'), v.get('pg'))
    rec = {'date': today, 'key': k, 'src': v.get('src'), 'kind': v.get('kind'), 'id': v.get('id'),
           'url': v.get('u'), 'title': v.get('t'), 'addr': v.get('addr'), 'price': v.get('p'),
           'ping': v.get('pg'), 'floor': v.get('floor'), 'age': v.get('age'),
           'dist_m': v.get('km'), 'form': v.get('form'), 'layout': v.get('lay'), 'sig': sig}
    det = None
    if v.get('kind') == 'sale' and v.get('src') == '591售' and v.get('id'):
        fresher = old.get('det') and old.get('sig') == sig and (time.time() - old.get('ts', 0)) < 6 * 86400
        if fresher:
            det = old['det']
        else:
            r0 = fetch_591_det(v['id'], 'sale')
            if r0 and r0 != 'ERR':
                det = r0
                new_det += 1
            elif r0 == 'ERR':
                det_fail.append(k)
                det = old.get('det')  # 限流時沿用舊明細，不留白
            time.sleep(0.8)
    elif v.get('src', '').startswith('信義') and v.get('id'):
        det = sy_det.get(v['id'])
    rec['det'] = det
    rec['ts'] = time.time()
    rows.append(rec)

with open(FA, 'a', encoding='utf-8') as f:
    for rec in rows:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
print('arch_items: 本期寫入 %s 列（新抓591明細 %s，明細抓取失敗 %s）' % (len(rows), new_det, len(det_fail)))

# ── 2) PTT 文章本體（靜態文，下架即失，存 html＋純文字）──
fptt = D + 'arch_ptt_posts.jsonl'
have = set()
if os.path.exists(fptt):
    for ln in open(fptt, encoding='utf-8'):
        try:
            have.add(json.loads(ln)['url'])
        except Exception:
            pass
n2 = 0
out = open(fptt, 'a', encoding='utf-8')
for k, v in ITEMS.items():
    u = v.get('u') or ''
    if 'ptt' not in u or u in have:
        continue
    try:
        h = requests.get(u, headers={'User-Agent': UA}, timeout=25).text
        body = re.sub(r'<[^>]+>', ' ', h)
        body = re.sub(r'\s+', ' ', body)
        out.write(json.dumps({'url': u, 'ts': time.time(), '標題': v.get('t'),
                              'html': h[:200000], 'text': body[:8000]}, ensure_ascii=False) + '\n')
        n2 += 1
    except Exception as e:
        print('ptt fail', u, str(e)[:30])
    time.sleep(0.5)
out.close()
if n2:
    print('archPTT 新增', n2)

# ── 3) PDF 快照（sig 變動才渲染；下架件保留最後一版）──
stf = D + 'pdf_state.json'
st = json.load(open(stf, encoding='utf-8')) if os.path.exists(stf) else {}
CHROME = (glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/headless_shell')) +
          glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/chrome')) +
          glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/headless_shell')))
if not CHROME:
    print('NO CHROMIUM — PDF 快照全缺')
pdf_ok = pdf_skip = pdf_fail = 0
pdf_missing = []
for rec in rows:
    k = rec['key']
    u = rec.get('url') or ''
    if not u.startswith('http'):
        pdf_missing.append((k, '無連結'))
        continue
    if st.get(k, {}).get('sig') == rec['sig'] and os.path.exists(st.get(k, {}).get('pdf', '')):
        rec['pdf'] = os.path.basename(st[k]['pdf'])
        pdf_skip += 1
        continue
    safe = re.sub(r'[^0-9A-Za-z_-]', '_', k)
    outp = PDFDIR + safe + '__' + today.replace('-', '') + '.pdf'
    done = False
    for attempt in range(2):
        try:
            subprocess.run([CHROME[0], '--headless', '--disable-gpu', '--no-sandbox',
                            '--virtual-time-budget=9000', '--run-all-compositor-stages-before-draw',
                            '--print-to-pdf=' + outp, '--no-pdf-header-footer', u],
                           capture_output=True, timeout=90)
            if os.path.exists(outp) and os.path.getsize(outp) > 5000:
                st[k] = {'sig': rec['sig'], 'pdf': outp, 'date': today}
                rec['pdf'] = os.path.basename(outp)
                pdf_ok += 1
                done = True
                break
        except Exception as e:
            print('pdf fail', k, str(e)[:40])
        time.sleep(2)
    if not done:
        pdf_fail += 1
        pdf_missing.append((k, '渲染失敗'))
        if not CHROME:
            break
    time.sleep(1.0)
json.dump(st, open(stf, 'w', encoding='utf-8'), ensure_ascii=False)
# 快取命中列也補 pdf 名（供 index.csv）
for rec in rows:
    if 'pdf' not in rec:
        p = (st.get(rec['key']) or {}).get('pdf')
        rec['pdf'] = os.path.basename(p) if p else ''

# arch_items.jsonl 的本期列補 pdf 欄（重寫本期日期列）
_keep = []
for ln in open(FA, encoding='utf-8'):
    try:
        if json.loads(ln).get('date') != today:
            _keep.append(ln)
    except Exception:
        _keep.append(ln)
with open(FA, 'w', encoding='utf-8') as f:
    for rec in rows:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    f.writelines(_keep)

# ── 4) 總覽表 index.csv（最新一期，Excel 直開）──
csvp = ARCH + 'index.csv'
with open(csvp, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['快照日', '鍵', '來源', '類別', '代號', '掛牌標題', '地址', '價格(萬/元月)', '坪數',
                '樓層', '屋齡', '距中心m', '型態', '格局', '連結', 'PDF檔名', '含完整明細', 'PDF快照日'])
    for rec in sorted(rows, key=lambda r: r['key']):
        w.writerow([today, rec['key'], rec['src'], ('銷售' if rec['kind'] == 'sale' else ('車位' if rec['kind'] == 'park' else ('車位出租' if rec['kind'] == 'parkrent' else '出租'))),
                    rec['id'], rec['title'], rec['addr'], rec['price'], rec['ping'], rec['floor'],
                    rec['age'], rec['dist_m'], rec['form'], rec['layout'], rec['url'],
                    rec.get('pdf', ''), 'Y' if rec.get('det') else 'N',
                    st.get(rec['key'], {}).get('date', '')])

tot = len(rows)
# Ed 12-03：下架重掛全量刊登頁快照入存檔目錄（報告只列2頁、其餘存這裡供後續參考）
try:
    import shutil
    shutil.copyfile(D + 'watch_status.json', ARCH + 'watch_status-' + today + '.json')
except Exception as e:
    print('WARN watch快照', e)
have_pdf = pdf_ok + pdf_skip
print('COVERAGE 頁面快照 %s/%s（本期新渲染 %s、快取沿用 %s、失敗 %s）｜欄位明細 %s/%s｜PTT正文新增 %s' % (
    have_pdf, tot, pdf_ok, pdf_skip, pdf_fail, sum(1 for r in rows if r.get('det')), tot, n2))
if pdf_missing:
    print('COVERAGE缺件 ' + '、'.join('%s(%s)' % x for x in pdf_missing[:20]))
print('ARCHDIR ' + ARCH)
