# 1127A 明細回填（Ed 12-01 首期存檔時 591 BFF 限流缺 61 筆售明細＋信義缺 detail 件）
# 慢速補抓：591售 BFF ware＋desc、信義缺件 SSR detail；就地更新 arch_items.jsonl 本期列＋index.csv
import sys, os, json, time, random, re, csv, glob
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests

D = os.path.expanduser('~/Task1127A/data/')
ARCH = '/mnt/d/h-data/1127a-archive/'
FA = D + 'arch_items.jsonl'
today = time.strftime('%Y-%m-%d')
H591 = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
HSY = {'User-Agent': UA, 'Accept-Language': 'zh-Tw,zh;q=0.9'}

ITEMS = json.load(open(D + 'report_items.json', encoding='utf-8'))
lines = [json.loads(l) for l in open(FA, encoding='utf-8')]
cur = [x for x in lines if x.get('date') == today]
if not cur:
    cur = [x for x in lines if x.get('date') == max(y.get('date', '') for y in lines)]
    today = max(y.get('date', '') for y in lines)
    print('回填日期改用最新期', today)

def get591(i):
    for a in range(3):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail?id=%s' % i,
                             headers=H591, timeout=20).json()
            w = j.get('ware') or {}
            if w:
                desc = ((j.get('description') or {}).get('context') or '')[:2000]
                loc = j.get('location') or {}
                return {'ware': w, 'desc': desc, 'lat': loc.get('lat'), 'lng': loc.get('lng')}
        except Exception:
            pass
        time.sleep(4 + 4 * a)
    return None

def getsy(code, kind):
    try:
        if kind == 'rent':
            u = 'https://www.sinyi.com.tw/rent/houseno/%s' % code
            h = requests.get(u, headers=HSY, timeout=25).text
            tt = re.search(r'<title>([^<]*)</title>', h)
            title = (tt.group(1) if tt else '').strip()
            mp = re.search(r'租金([\d,，]+)', title)
            mp2 = re.search(r'坪數[：:]\s*([\d.]+)\s*坪', h)
            tf = re.search(r'樓層[：:]\s*([^\s<|/]{1,12})/共(\d+)樓', h)
            ad = re.search(r'[一-龥]{2,4}市([一-龥0-9\-]{2,4}區[一-龥0-9\-]{2,30}?(?:路|街|道)(?:[一二三四]段)?[一-龥0-9\-]{0,15}(?:巷[一-龥0-9\-]{1,10})?(?:弄[一-龥0-9\-]{1,8})?(?:之?[一-龥0-9\-]{0,8}號)?)', h)
            kindk = ''
            for k in ('獨立套房', '分租套房', '雅房', '套房'):
                if k in h:
                    kindk = k
                    break
            return {'code': code, 'title': title[:80],
                    'price': int(mp.group(1).replace(',', '').replace('，', '')) if mp else None,
                    'ping': float(mp2.group(1)) if mp2 else None,
                    'floor': f"{tf.group(1)}/{tf.group(2)}F" if tf else '',
                    'addr': ad.group(1) if ad else '', 'kind': kindk, 'ok': 1, '_kind': 'rent'}
        u = 'https://www.sinyi.com.tw/buy/house/%s' % code
        h = requests.get(u, headers=HSY, timeout=25).text
        m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
        if not m:
            return None
        d = json.loads(m.group(1))
        buy = d['props']['initialReduxState']['buyReducer']
        dd = buy.get('detailData') or {}
        cd = buy.get('contentData') or {}
        la = dd.get('latitude') or cd.get('latitude')
        ln_ = dd.get('longitude') or cd.get('longitude')
        return {'code': code, 'lat': float(la) if la else None, 'lng': float(ln_) if ln_ else None,
                'addr': cd.get('address'), 'total': cd.get('totalPrice'), 'uni': cd.get('uniPrice'),
                'qz': cd.get('areaBuilding'), 'land': cd.get('areaLand'), 'floor': cd.get('floor'),
                'floors': cd.get('floors'), 'lay': cd.get('totalLayout'), 'age': cd.get('age'),
                'first': str(cd.get('firstDisplay') or '')[:10], 'ok': 1, '_kind': 'sale'}
    except Exception:
        return None

# 信義既有 detail 池（避免重抓）
sy_have = set()
for fn in ('sy_sale_detail.jsonl', 'sy_rent_detail.jsonl'):
    try:
        for ln in open(D + fn, encoding='utf-8'):
            try:
                sy_have.add(str(json.loads(ln).get('code')))
            except Exception:
                pass
    except FileNotFoundError:
        pass

n591 = nsy = f591 = fsy = 0
consec_fail = 0
for x in cur:
    v = ITEMS.get(x['key'], {})
    if x['src'] == '591售' and x['kind'] == 'sale' and not x.get('det') and x.get('id'):
        r0 = get591(x['id'])
        if r0:
            x['det'] = r0; n591 += 1; consec_fail = 0
        else:
            f591 += 1; consec_fail += 1
            if consec_fail >= 4:
                print('BFF 連續限流，休息 240s'); time.sleep(240); consec_fail = 0
        time.sleep(5 + random.random() * 4)
    elif str(x.get('src', '')).startswith('信義') and x.get('id') and not x.get('det'):
        c = x['id']
        if c in sy_have:
            continue
        r0 = getsy(c, x['kind'])
        if r0:
            x['det'] = r0; nsy += 1
            fn = D + ('sy_sale_detail.jsonl' if x['kind'] == 'sale' else 'sy_rent_detail.jsonl')
            with open(fn, 'a', encoding='utf-8') as f:
                f.write(json.dumps(r0, ensure_ascii=False) + '\n')
            sy_have.add(c)
        else:
            fsy += 1
        time.sleep(4 + random.random() * 3)

# 就地更新本期列
with open(FA, 'w', encoding='utf-8') as f:
    for x in lines:
        f.write(json.dumps(x, ensure_ascii=False) + '\n')

# index.csv 重寫
st = json.load(open(D + 'pdf_state.json', encoding='utf-8')) if os.path.exists(D + 'pdf_state.json') else {}
with open(ARCH + 'index.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['快照日', '鍵', '來源', '類別', '代號', '掛牌標題', '地址', '價格(萬/元月)', '坪數',
                '樓層', '屋齡', '距中心m', '型態', '格局', '連結', 'PDF檔名', '含完整明細', 'PDF快照日'])
    for x in sorted(cur, key=lambda r: r['key']):
        w.writerow([x['date'], x['key'], x['src'], '銷售' if x['kind'] == 'sale' else '出租',
                    x['id'], x['title'], x['addr'], x['price'], x['ping'], x['floor'], x['age'],
                    x['dist_m'], x['form'], x['layout'], x['url'], x.get('pdf', ''),
                    'Y' if x.get('det') else 'N', st.get(x['key'], {}).get('date', '')])
have = sum(1 for x in cur if x.get('det'))
print('回填完成 591售明細 +%s（仍缺 %s）｜信義 +%s（缺 %s）｜本期含明細 %s/%s' % (n591, f591, nsy, fsy, have, len(cur)))
