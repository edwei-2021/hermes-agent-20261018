# 1127A 來源3 永慶房屋：Googlebot UA SSR list 9區→卡片解析→公寓且建坪≥15→3km
import sys, os, json, time, re, subprocess, urllib.parse
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
BOT = 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'

def curl_bot(url):
    for a in range(3):
        r = subprocess.run(['curl', '-s', '-m', '25', '-A', BOT, '--doh-url', 'https://1.1.1.1/dns-query', '-L', url],
                           capture_output=True, timeout=40)
        t = r.stdout.decode('utf-8', 'ignore')
        if len(t) > 50000:
            return t
        time.sleep(2 + a * 2)
    return ''

TYPES_APT = ('公寓',)
all_items = {}
for dist_name in DISTRICTS:
    # 12-09 修：原 newhouse_filter 為新成屋頁（0 公寓→永慶售恆 0 件，Ed 發現）。
    # 改「公寓_kw」關鍵字頁（中山區 36 件、混少量非公寓由下游類型過濾兜底）＋?page= 分頁。
    pages = []
    for page in range(1, 6):
        url = ('https://buy.yungching.com.tw/list/'
               + urllib.parse.quote(f'台北市-{dist_name}_c/公寓_kw')
               + (f'?page={page}' if page > 1 else ''))
        hh = curl_bot(url)
        if not hh:
            break
        pages.append(hh)
        if len(set(re.findall(r'href="house/(\d+)"', hh))) < 20:
            break
        time.sleep(1.0)
    if not pages:
        print(dist_name, 'FAIL', flush=True)
        continue
    ids = set()
    for h in pages:  # 每頁各自切 block（錨點位移不可跨頁混用）
        anchors = list(re.finditer(r'href="house/(\d+)"', h))
        for i, m in enumerate(anchors):
            hid = m.group(1)
            if hid in ids:
                continue
            ids.add(hid)
            end = anchors[i + 1].start() if i + 1 < len(anchors) else m.start() + 2800
            block = re.sub(r'<[^>]+>', ' ', h[m.start():end])
            block = re.sub(r'\s+', ' ', block)
            mm = re.search(r'(台北市' + dist_name[:2] + r'區[一-龥0-9\-]{1,30}?(?:路|街|道)(?:[一二三四五六七八九1-9]段)?(?:[一-龥0-9\-]{1,10}巷)?(?:[一-龥0-9\-]{1,8}弄)?(?:之?[一-龥0-9\-]{1,8}號)?)', block)
            addr = mm.group(1) if mm else ''
            typ = next((t for t in ('住宅大樓', '電梯大楼', '電梯大樓', '華廈', '公寓', '透天厝', '別墅', '店舖', '店面') if t in block), '')
            pg = re.search(r'建坪\s*([\d.]+)', block)
            fl = re.search(r'(\d+(?:-\d+)?/\d+樓)', block)
            age = re.search(r'([\d.]+)年', block)
            wan = re.findall(r'([\d,]{3,8})\s*萬', block)
            lay = re.search(r'(\d房\(室\)\d廳\d衛)', block)
            price = None
            for w in wan:
                v = int(w.replace(',', ''))
                if 100 <= v <= 30000:
                    price = v
                    break
            all_items[hid] = {'id': hid, '地址': addr, '類型': typ, '建坪': float(pg.group(1)) if pg else None,
                              '樓層': fl.group(1) if fl else '', '屋齡': age.group(1) if age else '',
                              '格局': lay.group(1) if lay else '', '總價萬': price,
                              'url': f'https://buy.yungching.com.tw/house/{hid}', '區': dist_name}
    print(dist_name, 'cards', len(ids), 'cum', len(all_items), flush=True)
    time.sleep(1.0)
json.dump(list(all_items.values()), open(D + 'yc_all.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

out = []
for it in all_items.values():
    if it['類型'] not in TYPES_APT:
        continue
    if it['建坪'] is not None and it['建坪'] < 15:
        continue
    if not it['地址']:
        continue
    g = geo(it['地址'])
    if not g:
        continue
    dm, ok = in3k(g[0], g[1])
    if not ok:
        continue
    if it['建坪'] is not None and it['建坪'] < 15:
        continue
    out.append({'id': it['id'], '來源': '永慶', '地址': it['地址'], '總價萬': it['總價萬'], '建坪': it['建坪'],
                '每坪': round(it['總價萬'] / it['建坪']) if (it['總價萬'] and it['建坪']) else None,
                '樓層': it['樓層'], '屋齡': it['屋齡'], '格局': it['格局'], '距離m': dm, '定位': g[2], 'url': it['url']})
out.sort(key=lambda x: (x['總價萬'] or 9e9))
save_json(out, D + 'sale_yungcing.json')
print('永慶 公寓≥15 3km:', len(out), '(全卡片', len(all_items), ')')
