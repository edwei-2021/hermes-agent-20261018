# 1127A 來源3（Ed 12-02 方案1）：停車市場 ohmi.com.tw（Shopify）
# 站方 bot 牆：products.json/.js/search/suggest 全封（429/417）；只放 sitemap＋collection＋瀏覽器詳情。
# 正解：curl 抓 sitemap_products（全站 ID＋標題）→ 標題初篩車位 → Playwright 開 collection 頁過牆後
#       在 page 內用 fetch() 同源抓詳情 HTML → 抽 og:price/JSON-LD/地址/內容文字 → 門牌庫定位 → 3km 池。
# 出售/出租：標題含「出租/月租」→租；「出售/買賣/-sale」或價格>=50萬→售；兩者可雙掛。
# 純機械不在池層過濾（報告/watch 層排除，Ed 12-02 口徑）。
import asyncio, glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t1127lib import geo, in3k, save_json, park_class, N, D
from urllib.parse import quote

UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
D9 = ('中正區', '大同區', '中山區', '松山區', '大安區', '信義區', '士林區', '內湖區', '南港區')
D9N = ('中正', '大同', '中山', '松山', '大安', '信義', '士林', '內湖', '南港')
CITY = ('台北',) + D9N


def curl(url, to=25):
    r = subprocess.run(['curl', '-s', '-m', str(to), '--doh-url', 'https://1.1.1.1/dns-query', '-A', UA, url],
                       capture_output=True, timeout=to + 10)
    return r.stdout.decode('utf-8', 'ignore')


def load_ids():
    x = curl('https://ohmi.com.tw/sitemap_products_1.xml?from=1&to=99999999')
    if '<url>' not in x:
        x = curl('https://ohmi.com.tw/sitemap_products_1.xml')
    out = {}
    for b in re.findall(r'<url>.*?</url>', x, re.S):
        ml = re.search(r'products/([a-z0-9]+)', b)
        if not ml:
            continue
        t = re.search(r'<image:title>([^<]*)', b)
        out[ml.group(1)] = t.group(1).strip() if t else ''
    return out


CHROME = (glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/headless_shell')) +
          glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium*/chrome-linux*/chrome')))

JS_FETCH = r"""async (pid) => {
  const r = await fetch('/products/' + pid, {credentials:'same-origin'});
  if (!r.ok) return 'HTTP' + r.status;
  const h = await r.text();
  const g = (re) => { const m = h.match(re); return m ? m[1] : ''; };
  const out = {
    price: g(/"price":\s*"?([0-9]+)"?/) || g(/property="og:price:amount" content="([0-9.]+)"/),
    title: g(/<title>([^<]*)</),
    desc:  g(/property="og:description" content="([^"]*)"/),
    len:   h.length
  };
  return JSON.stringify(out);
}"""


def parse_og(desc):
    """og:description 是站方結構化表單文字：
    出租人/代理人… 停車場位置 台北市大同區萬全街 大樓名稱 … 車位種類 平面式 車格位置 …"""
    t = N(desc)
    addr = ''
    m = re.search(r'停車場位置\s*((?:臺|台)北市\S{2,3}區\S{2,25}?)(?=\s+(?:大樓名稱|車位種類|基地|車位|容車|其他|最短|最近|出租人|$))', t)
    if m:
        addr = m.group(1).replace('臺', '台').strip()
    kind = ''
    m = re.search(r'車位種類\s*(\S{2,8}?)(?=\s|車格|容車|$)', t)
    if m:
        kind = m.group(1)
    isrent = bool(re.search(r'出租人|承租人|最短租期|月租', t))
    issale = bool(re.search(r'所有權人|出售|買賣|售價|出讓|購買條件', t)) or not isrent
    return addr, kind, isrent, issale


async def run(ids):
    from playwright.async_api import async_playwright
    sale, rent = {}, {}
    try:  # 中繼續跑（Ed 12-02：全量約20分鐘，崩在中途不重來）
        for rec, kd in json.load(open(D + 'park_ohmi_resume.json', encoding='utf-8')):
            (rent if kd == 'R' else sale)[rec['id']] = rec
        print('續跑載入 售', len(sale), '租', len(rent), flush=True)
    except Exception:
        pass
    ids = [(p, t) for p, t in ids if p not in sale and p not in rent]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True, executable_path=CHROME[0] if CHROME else None,
                                     args=['--no-sandbox', '--disable-dev-shm-usage'])
        ctx = await b.new_context(locale='zh-TW', user_agent=UA.replace('Version/17.0 Mobile/15E148 Safari/604.1',
                                                                        'Chrome/126.0.0.0 Safari/537.36'))
        pg = await ctx.new_page()
        await pg.goto('https://ohmi.com.tw/collections/forsale?page=1', timeout=60000, wait_until='domcontentloaded')
        await pg.wait_for_timeout(2000)
        js = pg.evaluate
        fails = 0
        for n, (pid, title) in enumerate(ids, 1):
            if n % 40 == 0:
                print('進度', n, len(ids), '售', len(sale), '租', len(rent), flush=True)
                json.dump([(v, 'S') for v in sale.values()] + [(v, 'R') for v in rent.values()],
                          open(D + 'park_ohmi_resume.json', 'w', encoding='utf-8'))
            try:
                raw = await pg.evaluate(JS_FETCH, pid)
                d = json.loads(raw) if raw.startswith('{') else {}
            except Exception:
                d = {}
            if not d or d.get('len', 0) < 5000:
                fails += 1
                if fails >= 30:
                    print('連續失敗過多，中斷', flush=True)
                    break
                await pg.wait_for_timeout(1500)
                continue
            fails = 0
            pr = float(d.get('price') or 0)  # 站方 theme 層 price 直接為「元」；異常大者視為分補正
            if pr > 30000000:
                pr /= 100
            txt = N(title + ' ' + d.get('desc', ''))
            if any(w in txt for w in ('times', '全時', '時薪', '計時')) or '機車' in N(title):
                continue
            og_addr, og_kind, og_rent, og_sale = parse_og(d.get('desc', ''))
            addr = og_addr
            if not addr:
                m = re.search(r'((?:臺|台)北市\S{1,3}區|' + '|'.join(D9N) + r')[^\s，,。<>]{0,18}(?:路|街|巷|道)[^\s，,。<>]{0,14}',
                              txt.replace('臺', '台'))
                addr = m.group(0) if m else ''
            isrent = og_rent or ('出租' in N(title)) or ('月租' in N(title))
            issale = (not isrent) and (og_sale or any(w in N(title) for w in ('出售', '買賣', '售價', '欲售')) or pr >= 100000)
            # 售價：ohmi theme 層出售品 price 直接為「萬」；若見元制（≥10萬）換算萬
            px_wan = pr if 5 <= pr <= 3000 else (round(pr / 10000, 1) if pr >= 100000 else 0)
            cls = park_class((og_kind or '') + ' ' + txt)
            rec = {'id': pid, '標題': title[:90], '地址': addr, 'url': 'https://ohmi.com.tw/products/' + pid,
                   '分類': cls, '來源': 'ohmi', '距離m': None, 'n': None, 'e': None}
            # 定位（geo 回 (lat,lng,src)；in3k(lat,lng)->(距離m|None, ok)）
            g = None
            for cand in (addr, re.sub(r'^台北市?', '', addr) if addr else '', title):
                g = geo(cand) if cand else None
                if g:
                    break
            if g:
                dm, ok = in3k(g[0], g[1])
                rec['n'], rec['e'] = round(g[0], 6), round(g[1], 6)
                if ok:
                    rec['距離m'] = dm
            if isrent:
                r2 = dict(rec)
                r2['月租'] = int(pr) if 1000 <= pr <= 30000 else None
                if r2['月租'] and r2['距離m'] is not None:
                    rent[pid] = r2
            elif issale:
                s2 = dict(rec)
                s2['總價萬'] = px_wan or None
                if s2['總價萬'] and s2['距離m'] is not None:
                    sale[pid] = s2
            await pg.wait_for_timeout(350)
        await b.close()
    return sale, rent


def main():
    ids = load_ids()
    print('sitemap 全站', len(ids), flush=True)
    cand = {k: v for k, v in ids.items() if '車位' in v or '停車位' in v}
    # 標題带台北市/9區者優先；其餘也跑（標題可能只寫捷運站名）
    tpe = {k: v for k, v in cand.items() if any(w in v for w in CITY)}
    rest = {k: v for k, v in cand.items() if k not in tpe}
    order = list(tpe.items()) + list(rest.items())
    print('車位件', len(cand), '北市標題', len(tpe), flush=True)
    sale, rent = asyncio.run(run(order))
    s = [v for v in sale.values() if v['距離m'] is not None]
    r = [v for v in rent.values() if v['距離m'] is not None]
    supp = [dict(v, 補充=1) for v in sale.values() if v['距離m'] is None][:10]
    save_json(sorted(s, key=lambda x: x['距離m']) + supp, D + 'park_ohmi.json')
    save_json(sorted(r, key=lambda x: x['距離m']), D + 'park_ohmi_rent.json')
    print('ohmi車位 售池', len(s), '租池', len(r), '未定位補充', len(supp), flush=True)
    try:
        os.remove(D + 'park_ohmi_resume.json')  # 中繼檔只用於崩潰續跑，成功即清、下期全量重掃
    except OSError:
        pass
    print('OHMI_DONE', flush=True)


if __name__ == '__main__':
    main()
