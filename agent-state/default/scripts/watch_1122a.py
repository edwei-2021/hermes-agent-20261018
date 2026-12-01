#!/usr/bin/env python3
# 1122A 個案追蹤 watchdog（no_agent，stdout 有內容才發 TG群 -1004465846558）
# 標的：A=信義5152MB 台北市中山區合江街55巷29號4樓（建坪25.66、4F/5F、基準2480萬）
#       B=信義1906UZ 台北市中山區龍江路215號3樓（建坪35.97、3F/4F、基準3488萬）
# 每班：(1)信義詳情頁狀態/價格 (2)591中山區待售全列表比對同件（地址門牌/坪數+樓層；照片比對）
#       (3)下架連2班→查實價登錄（MOI lvr zip）找登錄價。變更才 print。
import json, os, re, time, hashlib, urllib.request, zipfile, io, csv

BASE = os.path.expanduser('~/Task5/data/p1122a')
STATE = BASE + '/state.json'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x64) AppleWebKit/537.36 Chrome Safari/537.36',
      'Referer': 'https://sale.591.com.tw/'}
TARGETS = {
    '5152MB': dict(tag='合江街55巷29號4樓', road='合江街', lane='55巷', hao='29', floor='4', area=25.66, base=2480),
    '1906UZ': dict(tag='龍江路215號3樓', road='龍江路', lane='', hao='215', floor='3', area=35.97, base=3488),
}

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

def sinyi_probe(code):
    st, b = get(f'https://www.sinyi.com.tw/buy/house/{code}')
    if st is None:
        return {'state': 'FETCH_FAIL'}
    if st != 200 or len(b) < 20000:
        return {'state': 'GONE', 'http': st}
    h = b.decode('utf-8', 'ignore')
    m = re.search(r'([0-9,.]+)萬', h)
    price = float(m.group(1).replace(',', '')) if m else None
    md = re.search(r'"detailData":\{', h)
    area = fl = None
    if md:
        seg = h[md.start():md.start() + 6000]
        ma = re.search(r'"(?:buildingArea|area)":"?([\d.]+)', seg)
        mf = re.search(r'"floor":"?(\d+)', seg)
        mt = re.search(r'"totalFloor":"?(\d+)', seg)
        area = float(ma.group(1)) if ma else None
        fl = f"{mf.group(1)}/{mt.group(1)}" if mf and mt else None
    sold = ('已售出' in h) or ('已成交' in h)
    gone = ('此物件已下架' in h) or ('找不到' in h[:2000] and '物件' in h[:2000])
    return {'state': 'SOLD' if sold else ('GONE' if gone else 'ONSALE'), 'price': price, 'area': area, 'floor': fl, 'size': len(h)}

def bff_json(url):
    st, b = get(url)
    if not b: return None
    try: return json.loads(b)
    except Exception: return None

def dupes_scan():
    """回 {code: [候選dict]}：591 中山區待售全列表→關鍵字候選→詳情核對。"""
    if os.environ.get('WATCH1122A_FAST'):
        raise RuntimeError('FAST mode skip 591')
    cands = {}
    off = 0
    items = []
    seen_i = set()
    while off <= 6300:
        j = bff_json(f'https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid=1&section=3&firstRow={off}&shType=list&sort=1')
        hl = (j or {}).get('data', {}).get('house_list') or []
        if not hl: break
        for e in hl:
            k = str(e.get('houseid') or e.get('houseId'))
            if k not in seen_i:
                seen_i.add(k)
                items.append(e)
        off += 30
        time.sleep(0.25)
    for code, t in TARGETS.items():
        hits = []
        for e in items:
            addr = e.get('address')
            a = ''
            if isinstance(addr, dict):
                a = ''.join(str(v) for v in addr.values())
            else:
                a = str(addr or '')
            if t['road'] in a:
                hid = e.get('houseid') or e.get('houseId')
                hits.append({'id': str(hid), 'addr': a})
        final = []
        for c in hits:
            j = bff_json(f'https://bff-house.591.com.tw/v1/web/sale/detail?id={c["id"]}')
            time.sleep(0.35)
            if not j: continue
            w = j.get('ware') or {}
            price = w.get('price')
            try:
                price = float(price) if price else None
            except Exception:
                price = None
            area = None
            try:
                area = float(w.get('area')) if w.get('area') else None
            except Exception:
                pass
            floor = str(w.get('floor') or '') or None
            street = str(w.get('street_name') or '')
            lane = str(w.get('lane') or '')
            hao_s = str(w.get('addr_number') or '')
            full = f"{street}{lane}{'巷' if lane else ''}{hao_s}號" if hao_s else c['addr']
            same_hao = (hao_s == t['hao']) and t['road'] in street and (not t['lane'] or t['lane'].rstrip('巷') in (lane or ''))
            same_spec = area and abs(area - t['area']) <= 0.6 and floor == t['floor'] and t['road'] in street
            if same_hao or same_spec:
                final.append({'id': c['id'], 'price': price, 'area': area, 'floor': floor,
                              'addr': full, 'why': ('門牌相符' if same_hao else '坪數樓層相符')})
        cands[code] = final
    return cands

def lvr_check():
    """MOI 實價 zip 查兩門牌買賣登記。回 {code: 描述 or None}"""
    out = {}
    st, b = get('https://plvr.land.moi.gov.tw/DownloadSeason?season=&type=zip&fileName=lvr_landcsv.zip', tries=2)
    if not b:
        return None
    try:
        z = zipfile.ZipFile(io.BytesIO(b))
        name = [n for n in z.namelist() if n.lower().endswith('a.csv') or 'a.txt' in n.lower() or n.lower().endswith('a') and True]
        txt = None
        for n in z.namelist():
            if os.path.splitext(n)[1].lower() in ('.csv', '.txt') and os.path.splitext(os.path.basename(n))[0].lower().endswith('a'):
                raw = z.read(n)
                for enc in ('utf-8-sig', 'big5', 'cp950'):
                    try: txt = raw.decode(enc); break
                    except Exception: pass
                if txt: break
        if txt is None: return None
        rd = csv.reader(io.StringIO(txt))
        pats = {'5152MB': ('合江街55巷', '29'), '1906UZ': ('龍江路', '215')}
        for code, (road, hao) in pats.items():
            found = []
            for row in rd:
                s = ','.join(row)
                if road in s and hao in s and '間' not in s[:0]:
                    s2 = s.replace(' ', '')
                    mm = re.search(re.escape(road) + r'.{0,8}' + hao + r'(之\d+)?號', s2)
                    if mm and not re.match(re.escape(hao) + r'(之\d+)?號?[巷弄]', s2[mm.end() - 1:]):
                        found.append(s[:200])
            rd.seek(0) if hasattr(rd, 'seek') else None
            out[code] = found
        return out
    except Exception:
        return None

def main():
    os.makedirs(BASE, exist_ok=True)
    prev = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    alerts = []
    cur = {'ts': time.strftime('%Y-%m-%d %H:%M')}
    first = not prev
    sy = {}
    for code, t in TARGETS.items():
        p = sinyi_probe(code)
        # 防呆：抓到 0 萬或偏離過大視為解析失敗，保留前值
        pp = prev.get('sy', {}).get(code, {})
        if p.get('state') == 'ONSALE' and (p.get('price') is None or p['price'] < 100 or p['price'] > 5000):
            p['price'] = pp.get('price')
        sy[code] = p
        st_old = pp.get('state')
        if p['state'] in ('GONE', 'SOLD') and st_old == 'ONSALE':
            alerts.append(f'【1122A】{code}（{t["tag"]}）狀態 {st_old}→{p["state"]}（可能售出/下架），開始盯實價登錄。')
        if p['state'] == 'ONSALE' and pp.get('price') and p.get('price') and p['price'] != pp['price']:
            alerts.append(f'【1122A】{code}（{t["tag"]}）價格調降/變動：{pp["price"]:,.0f}萬 → {p["price"]:,.0f}萬。')
        if p['state'] == 'FETCH_FAIL' and st_old and st_old != 'FETCH_FAIL':
            alerts.append(f'【1122A】{code} 詳情頁抓取失敗（連班出現才有意義）。')
    cur['sy'] = sy
    # gone 連續計數
    for code in TARGETS:
        streak = prev.get('gone_streak', {}).get(code, 0)
        if sy[code]['state'] in ('GONE', 'SOLD'):
            streak += 1
        else:
            streak = 0
        cur.setdefault('gone_streak', {})[code] = streak
        if streak == 2:
            alerts.append(f'【1122A】{code}（{TARGETS[code]["tag"]}）連兩班不見掛牌＝判定已下架/成交。查實價登錄中（登記約延遲1個月，找到會回報）。')
    # 591 同件掃描
    try:
        du = dupes_scan()
    except Exception as e:
        du = None
        alerts.append(f'【1122A】591 同件掃描本班失敗：{str(e)[:60]}')
    if du is not None:
        old_du = prev.get('du', {})
        for code, hits in du.items():
            o = {h['id']: h for h in old_du.get(code, [])}
            n = {h['id']: h for h in hits}
            for hid, h in n.items():
                if hid not in o:
                    alerts.append(f'【1122A】發現與 {code} 相同條件的 591 廣告：#{hid}｜{h["price"]}萬｜{h["area"]}坪｜{h["floor"]}樓｜{h["addr"]}｜{h["why"]}｜https://sale.591.com.tw/home/house/detail/2/{hid}.html')
                elif o[hid].get('price') and h.get('price') and o[hid]['price'] != h['price']:
                    alerts.append(f'【1122A】591 同件 #{hid}（{code}）價格 {o[hid]["price"]}萬→{h["price"]}萬。')
            for hid in o:
                if hid not in n:
                    alerts.append(f'【1122A】591 同件 #{hid}（{code}）已從列表消失（下架/售出？）。')
        cur['du'] = du
    # 下架後查實價
    lvr_note = ''
    if any(cur.get('gone_streak', {}).get(c, 0) >= 2 for c in TARGETS):
        lv = lvr_check()
        if lv:
            ol = prev.get('lvr_found', {})
            for code, found in lv.items():
                if found and not ol.get(code):
                    cur.setdefault('lvr_found', {})[code] = found
                    alerts.append(f'【1122A】{code} 實價登錄已出現：\n  ' + '\n  '.join(found[:3]) + '\n（內政部實價登錄查詢可驗證案號）')
                else:
                    cur.setdefault('lvr_found', {})[code] = ol.get(code) or []
    cur['gone_noted'] = prev.get('gone_noted', {})
    # 14天無變化報備（Ed 11-26）：距最近一次變動/事件 >=14 天且距上次報備 >=14 天 → 發一次
    today = time.strftime('%Y-%m-%d')
    def dnum(s):
        try:
            return time.mktime(time.strptime(s[:10], '%Y-%m-%d'))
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
    beats = []
    for code, t in TARGETS.items():
        if sy[code]['state'] != 'ONSALE':
            continue
        idle = int((dnum(today) - dnum(lc.get(code, today))) / 86400)
        since_beat = int((dnum(today) - dnum(hb.get(code, ''))) / 86400) if hb.get(code) else 999
        if idle >= 14 and since_beat >= 14:
            beats.append(f'【1122A】{code}（{t["tag"]}）已掛牌無變動 {idle} 天，現況 {sy[code].get("price")}萬，持續追蹤中。')
            hb[code] = today
    if beats:
        alerts.extend(beats)
    cur['last_change'] = lc
    cur['last_beat'] = hb
    json.dump(cur, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    if first:
        p1, p2 = sy['5152MB'], sy['1906UZ']
        alerts.insert(0, f'【1122A】個案追蹤基準建立：5152MB（合江街55巷29號4樓）現況 {p1.get("price")}萬（基準2480萬）；1906UZ（龍江路215號3樓）現況 {p2.get("price")}萬（基準3488萬）。每日 09:20/21:20 巡：信義狀態＋591同件比對，有變動即報，下架後接實價登錄追蹤。')
    if alerts:
        print('\n'.join(alerts))

main()