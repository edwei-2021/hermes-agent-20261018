# -*- coding: utf-8 -*-
# 任務5A-3 11-16 v2: 下架件兩線覆核
# A線 另掛: 591 已全站關掉 keyword 檢索(list 路由 404、BFF keyword 被無視、m.591 空殼)
#   → 改用 web_search「site:sale.591.com.tw 路段+巷」找同一目標另掛, 命中一律過 m.591 存活驗證
# B線 成交: 115 年實登 巷弄級+面積±25%（地址欄正體已是完整路徑，不再前置 district）
import json, os, re, time, requests, zipfile, io
from hermes_tools import web_search

D = os.path.expanduser('~/Task5/data/t5a')
MAIN = {str(x['id']): x for x in json.load(open(D + '/main.json'))}
SE4 = {str(x['id']): x for x in json.load(open(D + '/sel5.json'))}
st = json.load(open(D + '/t5a3_status1116.json'))
sel = json.load(open(D + '/t5a3_sel1116.json'))
Bc = set(sel['Bcand'])
pubfac_gone = set()
for ln in open(D + '/pubfac_dom.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    if r.get('gone'):
        pubfac_gone.add(str(r['id']))
dead = sorted(set(k for k, v in st.items() if v == 'dead') | (pubfac_gone & Bc))
own_pool = set(sel['A']) | Bc
print('DEAD', len(dead))

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36'
SESS = requests.Session(); SESS.headers.update({'User-Agent': UA})

def alive_mid(i):
    try:
        r = SESS.get(f'https://m.591.com.tw/v2/sale/{i}', timeout=12, allow_redirects=True)
        if r.status_code == 200:
            return True
        if r.status_code == 404:
            return False
        return None
    except Exception:
        return None

ROAD = re.compile(r'(?:臺北市|台北市)?([\u4e00-\u9fff]{1,3}[區市])([\u4e00-\u9fff0-9]+?(?:路|街|巷|道))(?:[一二三四五六七八九十\d]+段)?([\u4e00-\u9fff0-9]*(?:巷|弄)\d+弄?)?')
def road_key(addr):
    m = ROAD.search(addr or '')
    if not m:
        return ''
    d, road, lane = m.group(1), m.group(2), m.group(3) or ''
    if not lane:
        return ''
    return d + road + lane

def relist_line(x):
    """web_search 找同一標的可能另掛的 591 在售頁；回傳已驗證存活(200)的 id。"""
    addr = (x.get('addr') or '').translate(FW).replace('臺北市', '').replace('台北市', '')
    m = SEGROAD.search(addr)
    if not m:
        return []
    road = m.group(2)
    lane_m = re.search(r'(\d+(?:巷|弄)(?:\d+弄)?)', addr[len(road):] if addr.startswith(road) else addr)
    lane = lane_m.group(1) if lane_m else ''
    kw = road + lane
    hits = []
    try:
        res = web_search(f'site:sale.591.com.tw {kw}', limit=10)
        items = (res.get('data') or {}).get('web') or []
    except Exception:
        items = []
    for it in items:
        u = it.get('url') or ''
        mm = re.search(r'/2/(\d+)\.html', u) or re.search(r'detail2?-(\d+)\.html', u) or re.search(r'[?&](?:id|houseid)=(\d+)', u)
        if not mm:
            continue
        hid = mm.group(1)
        if hid == str(x['id']) or hid in own_pool:
            continue
        ok = alive_mid(hid)
        if ok is None:
            time.sleep(3)
            ok = alive_mid(hid)
        if ok:
            sn = (it.get('description') or it.get('snippet') or '')[:200]
            dead_road = road
            dlanes = set(re.findall(r'\d+巷|\d+弄', addr))
            slan = set(re.findall(r'\d+巷|\d+弄', sn))
            same_road = dead_road in sn or dead_road in (it.get('title') or '')
            same_lane = bool(dlanes) and bool(dlanes & slan)
            hits.append({'id': hid, 'url': u, 'src': 'web_search',
                         'title': (it.get('title') or '')[:60],
                         'same_road': same_road, 'confirmed': same_road and (same_lane or not dlanes)})
        time.sleep(0.8)
    for h in hits:
        h['lane_match'] = bool(lane and lane in (h.get('url') or ''))
    return hits

# ---------- 115 實登成交線索（巷/弄級）----------
ZIPD = '/mnt/d/h-data/lvr-cache/season'
ZIPS = [f'{ZIPD}/{s}.zip' for s in ('115S1', '115S2', '115S3')]
FW = str.maketrans('０１２３４５６７８９', '0123456789')
SEGROAD = re.compile(r'([\u4e00-\u9fff]{1,3}[區市])([\u4e00-\u9fff0-9]+?(?:路|街|道)(?:[一二三四五六七八九十\d]+段)?)(?:(\d+)巷)?')
def seg_key(addr):
    m = SEGROAD.search(addr or '')
    if not m:
        return None, None
    base = m.group(1) + m.group(2)
    lane = base + m.group(3) + '巷' if m.group(3) else None
    return lane, base

idx_lane, idx_road = {}, {}
for zp in ZIPS:
    with zipfile.ZipFile(zp) as z:
        with z.open('a_lvr_land_a.csv') as f:
            txt = io.TextIOWrapper(f, encoding='utf-8-sig').read()
    hdr = txt.split('\n', 1)[0].split(',')
    i_ad = hdr.index('土地位置建物門牌')
    i_ym = hdr.index('交易年月日'); i_ar = hdr.index('建物移轉總面積平方公尺'); i_pr = hdr.index('總價元')
    for line in txt.split('\n')[1:]:
        c = line.split(',')
        if len(c) < len(hdr):
            continue
        ymd = c[i_ym].strip()
        if not (ymd.isdigit() and len(ymd) == 7 and ymd[0] == '1'):
            continue
        yy, mm = int(ymd[:3]), int(ymd[3:5])
        if (yy + 1911) < 2025 or (yy + 1911) > 2026:
            continue
        ad = c[i_ad].translate(FW).replace('臺北市', '').replace('台北市', '')
        lane, base = seg_key(ad)
        try:
            ar = float(c[i_ar]) / 3.30578; pr = float(c[i_pr])
        except Exception:
            continue
        if pr <= 0 or ar <= 0 or not base:
            continue
        idx_road.setdefault(base, []).append((ad, ar, pr, f'{yy}-{mm:02d}'))
        if lane:
            idx_lane.setdefault(lane, []).append((ad, ar, pr, f'{yy}-{mm:02d}'))
print('IDX lane', len(idx_lane), 'road', len(idx_road))

def deal_clues(x):
    qz = x.get('qz') or 0
    if not qz:
        return []
    addr = (x.get('addr') or '').translate(FW).replace('臺北市', '').replace('台北市', '')
    lane, base = seg_key(addr)
    rows, lvl = [], None
    if lane and lane in idx_lane:
        rows, lvl = idx_lane[lane], 'lane'
    elif base and base in idx_road:
        rows, lvl = idx_road[base], 'road'
    out = []
    for ad, ar, pr, ym in rows:
        if qz * 0.75 <= ar <= qz * 1.25:
            out.append({'ym': ym, 'addr': ad, 'ping': round(ar, 2), 'tp_wan': round(pr / 10000), 'lvl': lvl})
    out.sort(key=lambda r: r['ym'], reverse=True)
    return out[:5]

res = {}
for i in dead:
    x = MAIN.get(i) or SE4.get(i)
    rl = relist_line(x)
    dl = deal_clues(x)
    res[i] = {'addr': x.get('addr'), 'qz': x.get('qz'), 'relist': rl, 'deals': dl}
    json.dump(res, open(D + '/t5a3_gonedetail1116.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(i, x.get('addr'), '| relist', len(rl), '| deals', len(dl), flush=True)
    time.sleep(1.2)
print('GONEDETAIL_DONE', sum(1 for v in res.values() if v['relist']) + sum(1 for v in res.values() if v['deals']))
