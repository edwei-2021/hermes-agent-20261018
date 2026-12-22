#!/usr/bin/env python3
# 1122A 個案追蹤 watchdog v2（no_agent；stdout 有內容才發 TG群 -1004465846558）
# 標的 A=信義5152MB 台北市中山區合江街55巷29號4樓（建坪25.66、4F/5F、基準2480萬）
#      B=信義1906UZ 台北市中山區龍江路215號3樓（建坪35.97、3F/4F、基準3488萬）
# v2（Ed 12-13 擴充）：追蹤單位由 URL 升級為「標的物」——跨來源掃描相同物件的銷售頁並比價；
#   單頁下架≠標的停售：全部頁面全下架＋下一輪（≥20h）覆核仍全下架 → 才播「確認不再銷售」→ 接實價登錄。
#   同件閘＝housedb 去重法：座標先行（锚點=信義詳情頁內嵌經緯度，12-13 Nominatim OSM 路名點交叉核對
#   龍江路34m／合江街主幹112m〔55巷東延，合理〕，兩源一致）→ 建坪±10%／總坪數(建+增建)→
#   樓層 → 格局(幾房幾廳) → 封面照 dHash（photo exact）。座標≤80m 強候選、80–150m 疑、>150m 拒。
#   跨頁價差 >2% 每日報乙次。資料源：591 中山區清單＋ware 詳情＋HTML 內嵌座標/封面；housedb 唯讀補充（有延遲）。
# v1 保留：信義狀態/價格告警、下架連2班、實價登錄、14天無變動報備。
import json, os, re, time, math, io, csv, zipfile, sqlite3, urllib.request
from PIL import Image

BASE = os.path.expanduser('~/Task5/data/p1122a')
STATE = BASE + '/state.json'
DB = '/mnt/d/h-data/housedb/houses.db'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x64) AppleWebKit/537.36 Chrome Safari/537.36',
      'Referer': 'https://sale.591.com.tw/'}
DIFF_TH = 0.02      # 跨頁價差門檻（Ed 12-13 定：>2% 才報）
PHASH_TH = 6        # 封面 dHash 漢明距離 ≤6 視為同圖
ALL_GONE_WAIT = 20 * 3600  # 全下架確認等待（≥20h＝隔日再一輪）
TARGETS = {
    '5152MB': dict(tag='合江街55巷29號4樓', road='合江街', lane='55', hao='29', floor='4', total='5',
                   area=25.66, base=2480, anchor=(25.056978, 121.540295)),
    '1906UZ': dict(tag='龍江路215號3樓', road='龍江路', lane='', hao='215', floor='3', total='4',
                   area=35.97, base=3488, anchor=(25.056635, 121.540628)),
}
# anchor 出處：信義詳情頁內嵌 "latitude"/"longitude"（2026-12-13 實取）。
# 交叉驗證（教訓：座標必向外驗證）：
#   ① data.taipei 民政局門牌池 tpe_door_202611.csv（EPSG:3826→4326）：
#      龍江路215號 25.056685,121.540630 → 距信義錨 6m ✓；合江街55巷29號 25.056978,121.540342 → 5m ✓
#      （池內55巷最高樓層=五樓，與信義 4F/5F 相符）
#   ② Nominatim OSM 路名點：龍江路 34m／合江街主幹 112m（55巷東延合理）✓
#   （overpass-api.de 已被永久封禁，勿再依賴）

CN = {'一': 1, '二': 2, '兩': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}

def cnum(s):
    s = (s or '').strip()
    if s.isdigit():
        return int(s)
    return CN.get(s[0]) if s else None

def get(url, tries=3, hdr=None):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=hdr or UA)
            r = urllib.request.urlopen(req, timeout=30)
            return r.status, r.read()
        except Exception:
            if i == tries - 1:
                return None, None
            time.sleep(4 * (i + 1))

def dist_m(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))

def dhash(b, size=8):
    try:
        im = Image.open(io.BytesIO(b)).convert('L').resize((size + 1, size))
        px = list(im.getdata())
        bits = 0
        for r in range(size):
            for c in range(size):
                bits = (bits << 1) | (1 if px[r * (size + 1) + c] < px[r * (size + 1) + c + 1] else 0)
        return bits
    except Exception:
        return None

def ham(a, b):
    return bin(a ^ b).count('1') if (a is not None and b is not None) else None

def og_cover_dhash(h):
    m = re.search(r'property="og:image" content="([^"]+)"', h)
    if not m:
        return None
    u = m.group(1)
    if u.startswith('//'):
        u = 'https:' + u
    st, b = get(u, tries=2, hdr={'User-Agent': UA['User-Agent']})
    return dhash(b) if b else None

def sinyi_probe(code):
    st, b = get(f'https://www.sinyi.com.tw/buy/house/{code}')
    if st is None:
        return {'state': 'FETCH_FAIL'}
    if st != 200 or len(b) < 20000:
        return {'state': 'GONE', 'http': st}
    h = b.decode('utf-8', 'ignore')
    m = re.search(r'([0-9,.]+)萬', h)
    price = float(m.group(1).replace(',', '')) if m else None
    sold = ('已售出' in h) or ('已成交' in h)
    gone = ('此物件已下架' in h) or ('找不到' in h[:2000] and '物件' in h[:2000])
    return {'state': 'SOLD' if sold else ('GONE' if gone else 'ONSALE'), 'price': price, 'size': len(h)}

def sinyi_anchor(code):
    """build 時取標的格局與封面 dHash（信義頁內嵌 '2房2廳' 與 og:image）。"""
    st, b = get(f'https://www.sinyi.com.tw/buy/house/{code}', tries=2)
    out = dict(rooms=None, halls=None, cover_dhash=None)
    if not b:
        return out
    h = b.decode('utf-8', 'ignore')
    m = re.search(r'([0-9一二兩三四五六七八九]+)\s*房\s*[+\-]?[0-9一二兩三四五六七八九]*\s*([0-9一二兩三四五六七八九]+)\s*廳', h)
    if m:
        out['rooms'] = cnum(m.group(1))
        out['halls'] = cnum(m.group(2))
    out['cover_dhash'] = og_cover_dhash(h)
    return out

def bff_json(url):
    st, b = get(url)
    if not b:
        return None
    try:
        return json.loads(b)
    except Exception:
        return None

def list_591_items():
    """591 中山區待售全列表（一次掃描兩標的共用）。回 [{'id','sn','area'}]。"""
    items, seen = [], set()
    off = 0
    while off <= 6300:
        j = bff_json(f'https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid=1&section=3&firstRow={off}&shType=list&sort=1')
        hl = (j or {}).get('data', {}).get('house_list') or []
        if not hl:
            break
        for e in hl:
            k = str(e.get('houseid') or e.get('houseId') or '')
            if k and k not in seen:
                seen.add(k)
                addr = e.get('address')
                sn = e.get('street_name') or ''
                if isinstance(addr, dict):
                    sn += ''.join(str(v) for v in addr.values())
                elif addr:
                    sn += str(addr)
                items.append({'id': k, 'sn': sn, 'area': e.get('area')})
        off += 30
        time.sleep(0.25)
    return items

def ware_591(hid):
    j = bff_json(f'https://bff-house.591.com.tw/v1/web/sale/detail?id={hid}')
    time.sleep(0.35)
    return (j or {}).get('ware') or {}

def html_meta_591(hid):
    """回 (座標 or None, 封面 dHash or None)。座標=HTML 內嵌 latitude/longitude。"""
    st, b = get(f'https://sale.591.com.tw/home/house/detail/2/{hid}.html', tries=2)
    time.sleep(0.3)
    if not b:
        return None, None
    h = b.decode('utf-8', 'ignore')
    la = re.search(r'"latitude":\s*"?([\d.]+)', h)
    lo = re.search(r'"longitude":\s*"?([\d.]+)', h)
    ll = (float(la.group(1)), float(lo.group(1))) if la and lo else None
    return ll, og_cover_dhash(h)

def housedb_aux(t):
    """housedb 唯讀補充表：錨點 120m 內待售刊登（座標回退點自然被距離排除）。回 list。"""
    rows = []
    try:
        con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True, timeout=30)
        con.row_factory = sqlite3.Row
        lat, lng = t['anchor']
        rs = con.execute("""SELECT l.source,l.source_id,p.lat,p.lng,p.building_ping,p.rooms,p.halls,p.baths,
            l.is_active,l.title,p.road,l.url,
            (SELECT price FROM listing_snapshot s WHERE s.listing_id=l.id ORDER BY fetched_at DESC LIMIT 1) price
            FROM listing l JOIN property p ON p.id=l.property_id
            WHERE l.listing_type='sale' AND p.district LIKE '%中山%'
              AND p.lat BETWEEN ? AND ? AND p.lng BETWEEN ? AND ? LIMIT 300""",
            (lat - 0.0015, lat + 0.0015, lng - 0.0015, lng + 0.0015)).fetchall()
        for r in rs:
            if not r['lat'] or not r['lng']:
                continue
            d = dist_m(t['anchor'], (r['lat'], r['lng']))
            if d > 120 or not r['is_active']:
                continue
            rows.append(dict(source=r['source'], source_id=r['source_id'], dist=int(d),
                             road=r['road'], price=r['price'], bp=r['building_ping'],
                             layout=f"{r['rooms']}房{r['halls']}廳{r['baths']}衛", url=r['url'] or '',
                             title=(r['title'] or '')[:30]))
        con.close()
    except Exception:
        pass
    return rows

def lvr_check():
    """MOI 實價 zip 查兩門牌買賣登記。回 {code: 描述 or None}"""
    out = {}
    st, b = get('https://plvr.land.moi.gov.tw/DownloadSeason?season=&type=zip&fileName=lvr_landcsv.zip', tries=2)
    if not b:
        return None
    try:
        z = zipfile.ZipFile(io.BytesIO(b))
        txt = None
        for n in z.namelist():
            if os.path.splitext(n)[1].lower() in ('.csv', '.txt') and os.path.splitext(os.path.basename(n))[0].lower().endswith('a'):
                raw = z.read(n)
                for enc in ('utf-8-sig', 'big5', 'cp950'):
                    try:
                        txt = raw.decode(enc)
                        break
                    except Exception:
                        pass
                if txt:
                    break
        if txt is None:
            return None
        rd = csv.reader(io.StringIO(txt))
        pats = {'5152MB': ('合江街55巷', '29'), '1906UZ': ('龍江路', '215')}
        for code, (road, hao) in pats.items():
            found = []
            for row in rd:
                s = ','.join(row)
                if road in s and hao in s:
                    s2 = s.replace(' ', '')
                    mm = re.search(re.escape(road) + r'.{0,8}' + hao + r'(之\d+)?號', s2)
                    if mm and not re.match(re.escape(hao) + r'(之\d+)?號?[巷弄]', s2[mm.end() - 1:]):
                        found.append(s[:200])
                rd = rd  # keep loop simple
            out[code] = found
            rd = csv.reader(io.StringIO(txt))
        return out
    except Exception:
        return None

def pg_line(k, pg):
    src = '信義' if k.startswith('sy:') else '591'
    pid = k.split(':', 1)[1]
    u = pg.get('url') or (f'https://sale.591.com.tw/home/house/detail/2/{pid}.html' if src == '591' else f'https://www.sinyi.com.tw/buy/house/{pid}')
    px = pg.get('price')
    return f"{src}#{pid}｜{'' if px is None else str(px) + '萬'}｜{pg.get('state')}｜{u}"

def main():
    os.makedirs(BASE, exist_ok=True)
    prev = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    first = not prev
    today = time.strftime('%Y-%m-%d')
    now = time.time()
    alerts = []
    cur = {'ts': time.strftime('%Y-%m-%d %H:%M')}
    old_targets = prev.get('targets', {})
    cur['targets'] = {}

    # ── 1) 信義主頁 ────────────────────────────────────────────
    sy = {}
    for code, t in TARGETS.items():
        p = sinyi_probe(code)
        pp = prev.get('sy', {}).get(code, {})
        if p.get('state') == 'ONSALE' and (p.get('price') is None or p['price'] < 100 or p['price'] > 5000):
            p['price'] = pp.get('price')
        sy[code] = p
        st_old = pp.get('state')
        if p['state'] in ('GONE', 'SOLD') and st_old == 'ONSALE':
            alerts.append(f'【1122A】{code}（{t["tag"]}）主頁狀態 {st_old}→{p["state"]}（可能售出/下架）。依跨頁覆核規則：先確認其他同件頁面是否仍在售，再判定標的。')
        if p['state'] == 'ONSALE' and pp.get('price') and p.get('price') and p['price'] != pp['price']:
            alerts.append(f'【1122A】{code}（{t["tag"]}）主頁價格調降/變動：{pp["price"]:,.0f}萬 → {p["price"]:,.0f}萬。')
        if p['state'] == 'FETCH_FAIL' and st_old and st_old != 'FETCH_FAIL':
            alerts.append(f'【1122A】{code} 詳情頁抓取失敗（連班出現才有意義）。')
    cur['sy'] = sy
    for code in TARGETS:
        streak = prev.get('gone_streak', {}).get(code, 0)
        streak = streak + 1 if sy[code]['state'] in ('GONE', 'SOLD') else 0
        cur.setdefault('gone_streak', {})[code] = streak

    # ── 2) 標的狀態（registry）─────────────────────────────────
    for code, t in TARGETS.items():
        ts_ = old_targets.get(code) or {}
        gate = dict(ts_.get('gate') or {})
        if not gate or 'built' not in gate:
            ax = sinyi_anchor(code)
            gate = dict(built=1, rooms=ax['rooms'], halls=ax['halls'], cover_dhash=ax['cover_dhash'],
                        anchor=list(t['anchor']), area=t['area'], floor=t['floor'])
        pages = ts_.get('pages', {})
        k = 'sy:' + code
        pg = pages.setdefault(k, dict(role='primary', first_seen=today, gone_streak=0,
                                      url=f'https://www.sinyi.com.tw/buy/house/{code}'))
        if sy[code]['state'] == 'ONSALE':
            pg.update(state='ONSALE', price=sy[code].get('price') or pg.get('price'), last_seen=today)
            pg['gone_streak'] = 0
        else:
            pg['state'] = sy[code]['state']
            pg['gone_streak'] = pg.get('gone_streak', 0) + 1
            if sy[code]['state'] != 'FETCH_FAIL':
                pg['last_gone'] = today
        cur['targets'][code] = dict(
            tag=t['tag'], anchor=list(t['anchor']), gate=gate, pages=pages,
            all_gone_since=ts_.get('all_gone_since'),
            all_gone_confirmed=ts_.get('all_gone_confirmed', 0),
            diff_noted=ts_.get('diff_noted', {}),
            suspect_noted=ts_.get('suspect_noted', {}),
            aux_noted=ts_.get('aux_noted', {}))

    # ── 3) 591 同件掃描（座標先行＋坪數/樓層/格局/封面照）────────
    du = {}
    if os.environ.get('WATCH1122A_FAST'):
        du = None
    else:
        try:
            items = list_591_items()
            for code, t in TARGETS.items():
                T = cur['targets'][code]
                gate = T['gate']
                hits, seen_ids = [], set()
                for e in items:
                    if t['road'] not in e['sn']:
                        continue
                    try:
                        ea = float(e.get('area') or 0)
                    except Exception:
                        ea = 0
                    if not (t['hao'] in e['sn'] or (ea and abs(ea - t['area']) <= t['area'] * 0.10)):
                        continue
                    w = ware_591(e['id'])
                    if not w:
                        continue
                    seen_ids.add(e['id'])
                    try:
                        area = float(w.get('area') or 0) or None
                    except Exception:
                        area = None
                    price = None
                    try:
                        price = float(w.get('price')) if w.get('price') else None
                    except Exception:
                        pass
                    floor = str(w.get('floor') or '').split('.')[0] or None
                    addarea = 0.0
                    try:
                        addarea = float(w.get('addarea') or 0)
                    except Exception:
                        pass
                    same_hao = (t['road'] in str(w.get('street_name') or '')
                                and str(w.get('addr_number') or '') == t['hao']
                                and (not t['lane'] or t['lane'] in str(w.get('lane') or '')))
                    area_ok = area and abs(area - t['area']) <= t['area'] * 0.10
                    floor_ok = floor == t['floor']
                    ll, cov = html_meta_591(e['id'])
                    d = dist_m(t['anchor'], ll) if ll else None
                    d_int = int(d) if d is not None else None
                    coords_ok = d is not None and d <= 80
                    coords_weak = d is not None and 80 < d <= 150
                    ph = ham(gate.get('cover_dhash'), cov)
                    photo_ok = ph is not None and ph <= PHASH_TH
                    r591 = cnum(str(w.get('room') or ''))
                    layout_ok = (gate.get('rooms') is None or r591 is None or r591 == gate['rooms'])
                    addr = str(w.get('street_name') or '') + (str(w.get('lane') or '') and f"{w.get('lane')}巷" or '') + (str(w.get('addr_number') or '') and f"{w.get('addr_number')}號" or '')
                    why = None
                    if (coords_ok or same_hao) and area_ok and floor_ok:
                        if not layout_ok and not photo_ok:
                            why_s = f'格局不符({r591}房 vs {gate.get("rooms")}房)'
                        else:
                            why = []
                            if coords_ok:
                                why.append(f'座標{d_int}m')
                            if same_hao:
                                why.append('門牌')
                            if photo_ok:
                                why.append(f'封面照同(漢明{ph})')
                            if not layout_ok and photo_ok:
                                why.append(f'格局不同({r591}房)以照定案')
                            why = '＋'.join(why)
                    if why:
                        hh = {'id': e['id'], 'price': price, 'area': area, 'floor': floor,
                              'addr': addr or e['sn'], 'why': why, 'dist': d_int,
                              'total': round((area or 0) + addarea, 2) if area else None}
                        hits.append(hh)
                        k5 = '591:' + e['id']
                        pages = T['pages']
                        p5 = pages.get(k5)
                        if p5 is None:
                            alerts.append(f'【1122A】發現與 {code} 相同物件的銷售頁（591）：#{e["id"]}｜{price}萬｜{area}坪（總{hh["total"]}）｜{floor}樓｜{addr}｜判定={why}｜https://sale.591.com.tw/home/house/detail/2/{e["id"]}.html')
                            pages[k5] = dict(role='dupe', first_seen=today, last_seen=today, state='ONSALE',
                                             price=price, gone_streak=0)
                        else:
                            if p5.get('state') not in (None, 'ONSALE'):
                                alerts.append(f'【1122A】591 同件 #{e["id"]}（{code}）重新掛牌回歸，標的確認仍在售。')
                            elif p5.get('price') and price and p5['price'] != price:
                                alerts.append(f'【1122A】591 同件 #{e["id"]}（{code}）價格 {p5["price"]}萬→{price}萬。')
                            p5.update(state='ONSALE', price=price or p5.get('price'), last_seen=today, gone_streak=0)
                    elif (same_hao and not (area_ok and floor_ok)) or (coords_weak and area_ok and floor_ok):
                        sk = f'{code}:{e["id"]}'
                        if T['suspect_noted'].get(sk) != today:
                            why_s = '門牌相同但坪數/樓層不符' if same_hao else f'座標偏遠({d_int}m)'
                            alerts.append(f'【1122A】疑似同件待人工覆核：591#{e["id"]}｜{price}萬｜{area}坪｜{floor}樓｜{addr}｜原因={why_s}')
                            T['suspect_noted'][sk] = today
                # registry 中 591 頁本輪未見 → GONE
                for k5, p5 in T['pages'].items():
                    if not k5.startswith('591:') or p5.get('state') != 'ONSALE':
                        continue
                    hid = k5.split(':', 1)[1]
                    if hid not in seen_ids:
                        p5['state'] = 'GONE'
                        p5['gone_streak'] = p5.get('gone_streak', 0) + 1
                        p5['last_gone'] = today
                        alerts.append(f'【1122A】591 同件 #{hid}（{code}）已從列表消失（下架/售出？）。標的是否停售，待全頁面覆核。')
                du[code] = [dict(id=h['id'], price=h['price'], area=h['area'], floor=h['floor'],
                                 addr=h['addr'], why=h['why']) for h in hits]
        except Exception as e:
            du = None
            alerts.append(f'【1122A】591 同件掃描本班失敗：{str(e)[:60]}')
    if du is not None:
        cur['du'] = du
    else:
        cur['du'] = prev.get('du', {})

    # ── 4) housedb 補充表（唯讀、有延遲；只提示不入 registry）──────
    if not os.environ.get('WATCH1122A_FAST'):
        for code, t in TARGETS.items():
            T = cur['targets'][code]
            for r in housedb_aux(t):
                sk = f"{r['source']}:{r['source_id']}"
                if sk in T['pages'] or sk == f'sinyi:{code}':
                    continue
                bp = r.get('bp')
                if not (r['road'] and t['road'] in r['road'] or (bp and abs(bp - t['area']) <= t['area'] * 0.10)):
                    continue
                if T['aux_noted'].get(sk) != today:
                    alerts.append(f'【1122A】housedb 發現疑似同件（未即時驗證，可能已過期）：{sk}｜{r["price"]}萬｜{bp}坪｜距{r["dist"]}m｜{r["title"]}')
                    T['aux_noted'][sk] = today

    # ── 5) 跨頁價差 >2%（每日每對一則）───────────────────────────
    if not os.environ.get('WATCH1122A_FAST'):
        for code in TARGETS:
            T = cur['targets'][code]
            act = [(k, pg) for k, pg in T['pages'].items() if pg.get('state') == 'ONSALE' and pg.get('price')]
            base = next(((k, pg) for k, pg in act if k == 'sy:' + code), act[0] if act else None)
            if not base:
                continue
            for k, pg in act:
                if k == base[0]:
                    continue
                p0, p1 = base[1]['price'], pg['price']
                if p0 and p1 and abs(p1 - p0) / max(p0, p1) > DIFF_TH:
                    dk = '|'.join(sorted([base[0], k]))
                    if T['diff_noted'].get(dk) != today:
                        alerts.append(f'【1122A】{code}（{TARGETS[code]["tag"]}）跨頁價差>2%：'
                                      f'{base[0]}={p0:,.0f}萬 vs {k}={p1:,.0f}萬（差{abs(p1-p0)/max(p0,p1)*100:.1f}%）。')
                        T['diff_noted'][dk] = today

    # ── 6) 全下架狀態機 ─────────────────────────────────────────
    lvr_watch = []
    for code, t in TARGETS.items():
        T = cur['targets'][code]
        prim = T['pages'].get('sy:' + code, {})
        prim_gone = cur['gone_streak'].get(code, 0) >= 2
        dup_pages = {k: pg for k, pg in T['pages'].items() if k.startswith('591:')}
        dup_active = [k for k, pg in dup_pages.items() if pg.get('state') == 'ONSALE']
        if prim_gone and prim.get('state') in ('GONE', 'SOLD'):
            if dup_active:
                gk = f'{code}-bystreak-{today}'
                if cur.setdefault('gone_noted', {}).get(code) != gk:
                    alerts.append(f'【1122A】{code}（{t["tag"]}）主頁下架，但相同物件其他頁面仍在售：\n  '
                                  + '\n  '.join(pg_line(k, T['pages'][k]) for k in dup_active)
                                  + '\n  → 標的仍在銷售，繼續追蹤。')
                    cur['gone_noted'][code] = gk
                T['all_gone_since'] = None
            else:
                if dup_pages:
                    if not T['all_gone_since']:
                        T['all_gone_since'] = now
                    elif not T['all_gone_confirmed'] and now - T['all_gone_since'] >= ALL_GONE_WAIT:
                        T['all_gone_confirmed'] = 1
                        alerts.append(f'【1122A】{code}（{t["tag"]}）全來源覆核完畢：主頁＋同件頁面全部下架（≥20h 兩輪），'
                                      f'確認不再銷售。開始盯實價登錄（登記延遲約1個月，找到登錄價會回報）。')
                else:
                    if T['all_gone_confirmed'] != 1:
                        alerts.append(f'【1122A】{code}（{t["tag"]}）連兩班不見掛牌且無其他同件頁面＝判定已下架/成交。查實價登錄中（登記約延遲1個月，找到會回報）。')
                        T['all_gone_confirmed'] = 1
                lvr_watch.append(code)
        elif prim.get('state') == 'ONSALE':
            ptgt = prev.get('targets', {}).get(code, {})
            if ptgt.get('all_gone_confirmed') and prev.get('gone_streak', {}).get(code, 0) >= 2:
                alerts.append(f'【1122A】{code}（{t["tag"]}）主頁重新掛牌，標的恢復銷售！')
                T['all_gone_confirmed'] = 0
            if T.get('all_gone_since') and not T.get('all_gone_confirmed'):
                T['all_gone_since'] = None
    cur['lvr_watch'] = sorted(set(lvr_watch) | set(prev.get('lvr_watch', [])))

    # ── 7) 實價登錄 ─────────────────────────────────────────────
    if cur['lvr_watch'] and not os.environ.get('WATCH1122A_FAST'):
        lv = lvr_check()
        if lv:
            ol = prev.get('lvr_found', {})
            for code in cur['lvr_watch']:
                found = lv.get(code) or []
                if found and not ol.get(code):
                    cur.setdefault('lvr_found', {})[code] = found
                    alerts.append(f'【1122A】{code} 實價登錄已出現：\n  ' + '\n  '.join(found[:3]) + '\n（內政部實價登錄查詢可驗證案號）')
                else:
                    cur.setdefault('lvr_found', {})[code] = ol.get(code) or []
        cur.setdefault('lvr_found', {})
    else:
        cur['lvr_found'] = prev.get('lvr_found', {})

    # ── 8) 14天無變化報備（Ed 11-26）────────────────────────────
    def dnum(s):
        try:
            return time.mktime(time.strptime((s or '')[:10], '%Y-%m-%d'))
        except Exception:
            return 0
    lc = dict(prev.get('last_change', {}))
    for a in alerts:
        for code in TARGETS:
            if code in a and lc.get(code) != today:
                lc[code] = today
    lc.setdefault('5152MB', '2026-11-22')
    lc.setdefault('1906UZ', '2026-11-22')
    hb = dict(prev.get('last_beat', {}))
    for code, t in TARGETS.items():
        if sy[code]['state'] != 'ONSALE':
            continue
        idle = int((dnum(today) - dnum(lc.get(code, today))) / 86400)
        since_beat = int((dnum(today) - dnum(hb.get(code, ''))) / 86400) if hb.get(code) else 999
        if idle >= 14 and since_beat >= 14:
            alerts.append(f'【1122A】{code}（{t["tag"]}）已掛牌無變動 {idle} 天，現況 {sy[code].get("price")}萬，持續追蹤中。')
            hb[code] = today
    cur['last_change'] = lc
    cur['last_beat'] = hb
    cur['gone_noted'] = cur.get('gone_noted', prev.get('gone_noted', {}))

    json.dump(cur, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    if first:
        p1, p2 = sy['5152MB'], sy['1906UZ']
        alerts.insert(0, f'【1122A】個案追蹤基準建立：5152MB（合江街55巷29號4樓）現況 {p1.get("price")}萬（基準2480萬）；1906UZ（龍江路215號3樓）現況 {p2.get("price")}萬（基準3488萬）。每日 09:20/21:20 巡：信義狀態＋591同件比對，有變動即報，下架後接實價登錄追蹤。')
    if alerts:
        print('\n'.join(alerts))

main()
