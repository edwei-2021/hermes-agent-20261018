# 信義房屋全量掃描正典（Ed 11-19 規則：房地產任務除 591 外必掃信義）
# 用法: python3 sinyi_scan.py <城市中文名> [--mode sale|rent] [--zip 308] [--refresh] [--nodetail]
#   例: python3 sinyi_scan.py 新竹縣            → data/sinyi/新竹縣_sale.jsonl
# 原理: 列表頁客戶端渲染＋API 掛 reCAPTCHA → 用 headless chromium 爬 SEO 頁路徑分頁 /N；
#       詳情頁 /buy/house/<代號> 是 SSR，requests 直取（土地類補使用分區/地坪單價）。
# 代號: 6碼=信義自售委託(真增量)；BS/VS/CS/CT 開頭=非信義物件(同業协銷,多與591重疊)→is_coop 標記。
import sys, os, re, json, time, math, unicodedata, glob
import requests
from playwright.sync_api import sync_playwright

OUT = os.path.expanduser('~/Task3/data/sinyi')
os.makedirs(OUT, exist_ok=True)
AREA_XML = os.path.expanduser('~/Task3/data/sinyi_area.xml')
RENT_XML = os.path.expanduser('~/Task3/data/sinyi/rent.xml')
RENT_CACHE = os.path.expanduser('~/Task3/data/sinyi/_rent_all.jsonl')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA}

# 城市 → 信義英文縣市 slug（其餘自動由 buy_area.xml 對 slug）
SLUG = {'台北市':'Taipei-city','新北市':'New-taipei-city','桃園市':'Taoyuan-city','台中市':'Taichung-city',
        '台南市':'Tainan-city','高雄市':'Kaohsiung-city','新竹市':'Hsinchu-city','新竹縣':'Hsinchu-county',
        '嘉義市':'Chiayi-city','嘉義縣':'Chiayi-county','基隆市':'Keelung-city','宜蘭縣':'Ilan-county',
        '苗栗縣':'Miaoli-county','彰化縣':'Changhwa-county','南投縣':'Nantou-county','雲林縣':'Yunlin-county',
        '屏東縣':'Pingtung-county','花蓮縣':'Hualien-county','台東縣':'Taitung-county','澎湖縣':'Penghu-county'}
COOP = re.compile(r'^(BS|VS|CS|CT)')

def area_zips(slug):
    """從 buy_area.xml 取該縣市全部郵遞3碼（快取 30 天）"""
    fresh = os.path.exists(AREA_XML) and time.time() - os.path.getmtime(AREA_XML) < 30*86400
    if not fresh:
        r = requests.get('https://www.sinyi.com.tw/buy_area.xml', headers=H, timeout=30)
        open(AREA_XML, 'w', encoding='utf-8').write(r.text)
    zips = sorted(set(re.findall(rf'/buy/area/map/{slug}/(\d{{3}})-zip', open(AREA_XML, encoding='utf-8').read())))
    return zips

SCRAPE_JS = """(() => {
  const sel = window.__SY_KIND === 'rent' ? 'a[href*="/rent/house/"]' : 'a[href*="/buy/house/"]';
  const cards=[...document.querySelectorAll(sel)].filter(a=>a.closest('[class*="list-item"]'));
  const seen=new Set(); const out=[];
  for(const a of cards){
    const m=a.getAttribute('href').match(/house\\/([A-Z0-9]+)/); if(!m)continue;
    const code=m[1]; if(seen.has(code))continue; seen.add(code);
    out.push([code, a.textContent.replace(/\\s+/g,'|').slice(0,420)]);
  }
  return JSON.stringify(out);
})()"""

def crawl(mode, slug, zip3, max_pages=200):
    """headless 爬單一走分頁，回傳 {code:text}；停＝連續2空頁或整頁零新件"""
    base = f'https://www.sinyi.com.tw/{"rent/list" if mode=="rent" else "buy/list"}/{slug}/{zip3}-zip'
    got, empty_streak = {}, 0
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(user_agent=UA)
        for n in range(1, max_pages + 1):
            url = base + ('' if n == 1 else f'/{n}')
            for attempt in range(3):
                try:
                    pg.goto(url, wait_until='domcontentloaded', timeout=45000)
                    break
                except Exception:
                    time.sleep(2 + attempt * 2)
            else:
                break
            try:
                pg.wait_for_selector('a[href*="/house/"]', timeout=12000)
            except Exception:
                pass
            time.sleep(1.5)
            pg.evaluate(f"window.__SY_KIND='{mode}'")
            rows = json.loads(pg.evaluate(SCRAPE_JS))
            if not rows:
                empty_streak += 1
                if empty_streak >= 2: break
                continue
            empty_streak = 0
            new = 0
            for c, t in rows:
                if c not in got: got[c] = t; new += 1
            if new == 0 and n > 1: break
        b.close()
    return got

CARD_TYPE = r'(透天|華廈|公寓|別墅|别墅|店鋪|店面|產品增建|大樓|土地|車位|廠房|辦公室)'
def parse(code, txt, mode):
    """卡片文字 → 591 相容列（sale: price=萬；rent: price=元/月）"""
    a = unicodedata.normalize('NFKC', txt)
    maddr = re.search(r'([\u4e00-\u9fa5]{2}(?:市|縣))([\u4e00-\u9fa5]{1,3}(?:區|鄉|鎮|市))?([\u4e00-\u9fa5A-Za-z0-9\-之]{0,25}?(?:路|街|道|段)(?:\d+巷)?(?:\d+弄)?(?:\d+(?:之\d+)?)?號?)', a)
    city, town, road = (maddr.groups() if maddr else (None, None, ''))
    typ = re.search(CARD_TYPE + r'\d', a) or re.search(CARD_TYPE, a)
    typ = typ.group(1) if typ else ''
    age = (re.search(r'([0-9]{1,2}\.[0-9])年', a) or [None, None])[1]
    area = (re.search(r'建坪\|?([0-9.]+)', a) or [None, None])[1]
    land_area = (re.search(r'地坪([0-9.]+)坪', a) or [None, None])[1]
    prices = [int(x.replace(',', '')) for x in re.findall(r'([0-9,]{2,9})萬', a)]
    addr_txt = a[maddr.start():maddr.start() + 40].split('|')[0].rstrip('-') if maddr else ''
    addr_txt = re.sub(r'(?:土地)?地坪.*$', '', addr_txt).strip()
    row = dict(source='sinyi', code=code, is_coop=bool(COOP.match(code)) or '非信義' in a,
               title=a.split(city)[0][:26] if city else a[:26],
               address=addr_txt,
               county=city, section_name=town or '', street=road,
               build_purpose=typ, houseage=float(age) if age else None,
               area=float(land_area) if (land_area and typ == '土地') else (float(area) if area else None))
    if mode == 'rent':
        pm = re.search(r'([0-9.]+)萬/月', a) or re.search(r'([0-9,]{4,7})元/月', a)
        if pm:
            row['price'] = int(float(pm.group(1)) * 10000) if '萬' in pm.group(0) else int(pm.group(1).replace(',', ''))
    else:
        if prices:
            row['price'] = min(prices)          # 雙價＝原價+現價，取現價
            row['price_orig'] = max(prices)
        row['price_has_carport'] = '含車位' in a
    return row

def detail_land(code):
    """土地詳情頁 SSR：使用分區＋地坪單價"""
    try:
        h = requests.get(f'https://www.sinyi.com.tw/buy/house/{code}', headers=H, timeout=25).text
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '|', h))
        uz = re.search(r'使用分區\|*([^|;]{2,25})', t)
        lu = re.search(r'地坪單價\|*([0-9.]+)', t)
        return {'land_use': uz.group(1).strip() if uz else '', 'land_unit': float(lu.group(1)) if lu else None}
    except Exception:
        return {}

def rent_detail(code):
    """租屋詳情 /rent/houseno/<代號> SSR：標題帶 縣市+區+租金；正文 坪數/樓層/格局/路段。"""
    try:
        h = requests.get(f'https://www.sinyi.com.tw/rent/houseno/{code}', headers=H, timeout=25).text
        m = re.search(r'<title>([^<]*)</title>', h)
        title = (m.group(1) if m else '').strip()
        mc = re.match(r'(台北市|新北市|桃園市|台中市|台南市|高雄市|新竹市|新竹縣|嘉義市|嘉義縣|基隆市|宜蘭縣|苗栗縣|彰化縣|南投縣|雲林縣|屏東縣|花蓮縣|台東縣|澎湖縣)([一-龥]{1,4}[區市鄉鎮])', title)
        if not mc:
            return None
        mp = re.search(r'租金([\d,，]+)', title) or re.search(r'([\d,]{2,})\s*元/月', h)
        mp2 = re.search(r'坪數[：:]\s*([\d.]+)\s*坪', h)
        tf = re.search(r'樓層[：:]\s*([^\s<|/]{1,12})/共(\d+)樓', h)
        lay = re.search(r'格局[：:]\s*([^<|\s]{1,12})', h)
        addr = re.search(r'[一-龥]{2,6}(?:市)[一-龥]{2,6}(?:區)[一-龥0-9]{2,25}(?:路|街|巷|道|段)[一-龥0-9]{0,12}', h)
        typ = ''
        for k in ('店面', '套房', '整棟', '辦公室', '停車場'):
            if k in title: typ = k; break
        return {'code': code, 'city': mc.group(1), 'district': mc.group(2),
                'address': addr.group(0) if addr else '',
                'price': int((mp or mp).group(1).replace(',', '').replace('，', '')) if mp else None,  # 元/月
                'ping': float(mp2.group(1)) if mp2 else None,
                'floor': f"{tf.group(1)}/共{tf.group(2)}樓" if tf else '',
                'lay': (lay.group(1) if lay else typ) or '',
                'title': title[:70],
                'url': f'https://www.sinyi.com.tw/rent/houseno/{code}'}
    except Exception:
        return None

def rent_sitemap():
    """租屋正源＝rent.xml sitemap（全站、免瀏覽器）→ 全域快取 _rent_all.jsonl 增量。"""
    os.system(f'curl -s -A "{UA}" https://www.sinyi.com.tw/rent.xml -o {RENT_XML}.tmp && mv {RENT_XML}.tmp {RENT_XML}')
    codes = re.findall(r'rent/houseno/([A-Z0-9]+)', open(RENT_XML).read())
    done = {}
    if os.path.exists(RENT_CACHE):
        for ln in open(RENT_CACHE):
            try:
                r = json.loads(ln); done[r['code']] = r
            except Exception:
                pass
    f = open(RENT_CACHE, 'a', buffering=1)
    n = ok = 0
    for c in codes:
        if c in done:
            continue
        r = rent_detail(c)
        if r:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            done[c] = r; ok += 1
        n += 1
        if n % 300 == 0:
            print(f'rent_sitemap fetched={n} ok={ok}', flush=True)
        time.sleep(0.12)
    f.close()
    print(f'rent_sitemap new={n} ok={ok} cache={len(done)} live_sitemap={len(codes)}', flush=True)
    return set(codes), list(done.values())

def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    city = args[0]
    mode = 'rent' if '--mode' in sys.argv and 'rent' in sys.argv else 'sale'
    zips = [sys.argv[sys.argv.index('--zip') + 1]] if '--zip' in sys.argv else None
    refresh = '--refresh' in sys.argv
    nodetail = '--nodetail' in sys.argv
    slug = SLUG.get(city)
    if not slug:
        sys.exit(f'unknown city {city}; slugs: {list(SLUG)}')
    if mode == 'rent':
        live, rows = rent_sitemap()
        sel = [r for r in rows if r['city'] == city and r['code'] in live]
        with open(f'{OUT}/{city}_rent.jsonl', 'w', encoding='utf-8') as fw:
            for r in sel:
                fw.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(f'SINYI_SCAN_DONE {city} rent total={len(sel)} new=sitemap', flush=True)
        return
    zips = zips or area_zips(slug)
    path = f'{OUT}/{city}_{mode}.jsonl'
    done = set()
    if os.path.exists(path) and not refresh:
        for ln in open(path):
            try: done.add(json.loads(ln)['code'])
            except Exception: pass
    f = open(path, 'a', buffering=1)
    tot = new_tot = 0
    for z in zips:
        got = crawl(mode, slug, z)
        new = 0
        for code, txt in got.items():
            if code in done: continue
            r = parse(code, txt, mode)
            r['zip'] = z; r['url'] = f'https://www.sinyi.com.tw/{"rent" if mode=="rent" else "buy"}/house/{code}'
            if mode == 'sale' and not nodetail and r.get('build_purpose') == '土地':
                r.update(detail_land(code))
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            done.add(code); new += 1
        tot += len(got); new_tot += new
        print(f'{city} zip{z}: cards={len(got)} new={new} total={len(done)}', flush=True)
    f.close()
    print(f'SINYI_SCAN_DONE {city} {mode} total={len(done)} new={new_tot}', flush=True)

if __name__ == '__main__':
    main()
