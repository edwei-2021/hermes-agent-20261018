# 1127A 下架與重掛追蹤器（Ed 11-29 新規則）
# 登記所有「曾列出」的銷售/出租標的（含歷期報告檔回溯播种）；每期核對現況：
#   下架/停止刊登 → 先以物理鍵在當期全池找同一標的物的其他刊登頁面（重掛），再宣告。
# 物理鍵正教訓（跨區同名坑）：完整「路名＋(巷/弄)＋N號」比對，且 N號後緊接巷/弄＝不同件；
#   無門牌時退回：同巷弄＋權狀/建坪±0.6＋同樓層。
# 產出 data/watch_status.json 供 report1127a 出【下架與重掛追蹤】節。
import os, re, json, time, glob, sys
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import D, dohpatch, http_get, park_class

TODAY = time.strftime('%Y-%m-%d')
WLF = D + 'watchlist.jsonl'
OUTF = D + 'watch_status.json'
dohpatch()

def jl(p):
    out = []
    try:
        for ln in open(p, encoding='utf-8'):
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    except FileNotFoundError:
        pass
    return out

def ld(f, default=None):
    try:
        return json.load(open(D + f, encoding='utf-8'))
    except Exception:
        return default if default is not None else []

# ── 物理鍵 ──
def phys(addr, area=None, floor=None):
    a = re.sub(r'\s', '', str(addr or ''))
    a = a.replace('臺', '台')
    a = re.sub(r'^(台北市|新北市|基隆市)', '', a)
    core = a
    base, num = '', ''
    m1 = re.match(r'^(.*(?:巷|弄))(.*)$', core)      # 最深巷/弄＝base（貪婪取最後一個）
    if m1:
        b, rest, tail = m1.group(1), m1.group(2), ''
        m2 = re.match(r'^(\d+號?)(.*)$', rest)
        if m2:
            rest, tail = m2.group(1), m2.group(2)
    else:
        m1 = re.match(r'^(.*?(?:段|街|路|道))(\d+號)(.*)$', core)
        b, rest, tail = (m1.group(1), m1.group(2), m1.group(3)) if m1 else ('', '', '')
    if m1:
        nm = re.match(r'^(\d+)號?$', rest)
        if nm and not tail.startswith(('巷', '弄')):  # 號後緊接巷/弄＝跨層級不同件，不成號鍵
            num = str(int(nm.group(1)))
        base = b
    base_nd = re.sub(r'^.*?(?:區|鄉|鎮)', '', base)   # 去行政區變體（來源有無區不一致）
    fl = re.match(r'^\s*(\d+)', str(floor or ''))
    floor_s = fl.group(1) if fl else ''
    if not floor_s:
        fm = re.search(r'(\d+)[樓F]', tail or core)
        floor_s = fm.group(1) if fm else ''
    return {'base': base, 'bnd': base_nd, 'num': num, 'area': area, 'floor': floor_s}


def _beq(p1, p2):
    b1, b2 = p1.get('base') or '', p2.get('base') or ''
    if not b1 or not b2:
        return False
    n1, n2 = p1.get('bnd') or b1, p2.get('bnd') or b2
    return b1 == b2 or b1 == n2 or n1 == b2

def area_of(r):
    for k in ('權狀坪', '建坪', '坪', '列表坪'):
        v = r.get(k)
        try:
            if v:
                return float(v)
        except Exception:
            pass
    return None

def is_same(p1, p2):
    f1, f2 = p1.get('floor') or '', p2.get('floor') or ''
    if _beq(p1, p2) and p1.get('num') and p1['num'] == p2.get('num'):
        # 同門牌但兩方樓層皆知且不同＝同建築不同戶，不算
        if f1 and f2 and f1 != f2:
            return None
        return '門牌'
    a1, a2 = p1.get('area'), p2.get('area')
    if p1.get('num') and p2.get('num') and p1['num'] != p2['num']:
        return None                       # 兩方門牌皆知且不同＝同巷不同家
    if _beq(p1, p2) and a1 and a2 and abs(a1 - a2) <= 0.6 and f1 and f1 == f2:
        return '同巷＋坪＋樓'
    return None

# ── 當期現池（raw 3km，未经報告層過濾＝口徑變動不誤判下架） ──
def url591sale(i):
    return 'https://sale.591.com.tw/home/house/detail/2/%s.html' % i

cur = {}
_det = {str(d.get('id')): d for d in jl(D + 'det_591.jsonl')}
_flmap = {str(d['id']): str(d['floor']) for d in jl(D + 'rent_floor.jsonl') if d.get('floor')}


def psale(r):
    d = _det.get(str(r['id'])) or {}
    a = d.get('addr') or r.get('地址') or ''
    try:
        ar = float(d.get('qz')) if d.get('qz') else area_of(r)
    except Exception:
        ar = area_of(r)
    fl = str(d.get('floor') or '') or str(r.get('樓層') or '')
    return phys(a, ar, fl)


for r in ld('sale_591.json'):
    k = '591售:' + str(r['id'])
    cur[k] = {'src': '591售', 'id': str(r['id']), 'kind': '售', 'url': url591sale(r['id']),
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': psale(r)}
for r in ld('sale_sinyi.json'):
    k = '信義售:' + str(r['code'])
    cur[k] = {'src': '信義售', 'id': str(r['code']), 'kind': '售',
              'url': 'https://www.sinyi.com.tw/buy/house/%s' % r['code'],
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), area_of(r), r.get('樓層'))}
for r in ld('sale_yungcing.json'):
    k = '永慶售:' + str(r.get('id') or r.get('code') or r.get('url'))
    cur[k] = {'src': '永慶售', 'id': k.split(':', 1)[1], 'kind': '售', 'url': r.get('url', ''),
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), area_of(r), r.get('樓層'))}
for r in ld('sale_ptt.json') + ld('sale_ptt_supp.json'):
    k = 'PTT售:' + re.sub(r'\W', '', str(r.get('url')))[-24:]
    cur[k] = {'src': 'PTT售', 'id': k.split(':', 1)[1], 'kind': '售', 'url': r.get('url', ''),
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), area_of(r), r.get('樓層'))}
for r in ld('park_591.json'):
    if park_class(str(r.get('標題') or '') + ' ' + str(r.get('車型') or '')) == '機械':
        continue  # Ed 12-02：純機械車位排除
    k = '591車:' + str(r['id'])
    cur[k] = {'src': '591車', 'id': str(r['id']), 'kind': '車', 'url': url591sale(r['id']),
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('park_sinyi.json'):
    if park_class(str(r.get('標題') or '') + ' ' + str(r.get('車型') or '')) == '機械':
        continue
    k = '信義車:' + str(r['code'])
    cur[k] = {'src': '信義車', 'id': str(r['code']), 'kind': '車',
              'url': 'https://www.sinyi.com.tw/buy/house/%s' % r['code'],
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('park_591_rent.json'):
    if r.get('分類') == '機械':
        continue  # Ed 12-02：純機械車位排除
    k = '591車租:' + str(r['id'])
    cur[k] = {'src': '591車租', 'id': str(r['id']), 'kind': '車租', 'url': f"https://rent.591.com.tw/{r['id']}",
              'addr': r.get('地址') or '', 'price': r.get('月租'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('park_sinyi_rent.json'):
    if r.get('分類') == '機械':
        continue
    k = '信義車租:' + str(r['code'])
    cur[k] = {'src': '信義車租', 'id': str(r['code']), 'kind': '車租',
              'url': 'https://www.sinyi.com.tw/rent/houseno/%s' % r['code'],
              'addr': r.get('地址') or '', 'price': r.get('月租'), 'p': phys(r.get('地址'), r.get('坪'), '')}
# Ed 12-02 三來源1+3：ohmi＋PTT 車位（純機械同規則排除）
for r in ld('park_ohmi.json'):
    if r.get('分類') == '機械':
        continue
    k = 'ohmi車:' + str(r['id'])
    cur[k] = {'src': 'ohmi車', 'id': str(r['id']), 'kind': '車', 'url': r.get('url', ''),
              'addr': r.get('地址') or '', 'price': r.get('總價萬'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('park_ohmi_rent.json'):
    if r.get('分類') == '機械':
        continue
    k = 'ohmi車租:' + str(r['id'])
    cur[k] = {'src': 'ohmi車租', 'id': str(r['id']), 'kind': '車租', 'url': r.get('url', ''),
              'addr': r.get('地址') or '', 'price': r.get('月租'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('park_ptt_rent.json'):
    if r.get('分類') == '機械':
        continue
    k = 'PTT車租:' + re.sub(r'\W', '', str(r.get('url')))[-24:]
    cur[k] = {'src': 'PTT車租', 'id': k.split(':', 1)[1], 'kind': '車租', 'url': r.get('url', ''),
              'addr': r.get('地址') or '', 'price': r.get('月租'), 'p': phys(r.get('地址'), r.get('坪'), '')}
for r in ld('rent_591.json') + ld('rent_591_nopin.json'):
    k = '591租:' + str(r['id'])
    cur[k] = {'src': '591租', 'id': str(r['id']), 'kind': '租', 'url': 'https://rent.591.com.tw/%s' % r['id'],
              'addr': r.get('地址') or '', 'price': r.get('月租'),
              'p': phys(r.get('地址'), area_of(r), _flmap.get(str(r['id'])) or r.get('樓層'))}
for r in ld('rent_sinyi.json'):
    k = '信義租:' + str(r['code'])
    cur[k] = {'src': '信義租', 'id': str(r['code']), 'kind': '租',
              'url': 'https://www.sinyi.com.tw/rent/house/%s' % r['code'],
              'addr': r.get('地址') or '', 'price': r.get('月租'), 'p': phys(r.get('地址'), area_of(r), r.get('樓層'))}

# ── registry 載入＋歷期報告檔播种 ──
reg = {r['key']: r for r in jl(WLF)}

def seed_from_reports():
    u_re = [('591售', r'https://(?:sale\.591\.com\.tw/home/house/detail/2|buy\.591\.com\.tw)/(\d+)'),
            ('591租', r'https://rent\.591\.com\.tw/(\d+)'),
            ('信義售', r'https://www\.sinyi\.com\.tw/buy/house/([0-9A-Z]+)'),
            ('信義租', r'https://www\.sinyi\.com\.tw/rent/house/([0-9A-Z]+)')]
    detc = {}
    for ln in jl(D + 'det_591.jsonl'):
        detc[str(ln.get('id'))] = ln
    def p4(src, code, addr, area, fl):
        d = detc.get(code) if src == '591售' else None
        if d and d.get('qztry') and (d.get('addr') or d.get('qz')):
            a2 = d.get('addr') or addr
            ar = float(d['qz']) if d.get('qz') else area
            fl2 = str(d.get('floor') or '') or fl
            return phys(a2, ar, fl2)
        return phys(addr, area, fl)
    for f in sorted(glob.glob(os.path.expanduser('~/Task1127A/任務1127A-*.txt'))):
        dm = re.search(r'(\d{4}-\d{2}-\d{2})', f)
        d = dm.group(1) if dm else ''
        for ln in open(f, encoding='utf-8'):
            if '｜' not in ln or 'http' not in ln:
                continue
            if re.match(r'^\s*(新增|下架|調價)[：:]', ln):   # 與上期比較行不是刊登列
                continue
            fields = ln.strip().split('｜')
            url = fields[-1].strip()
            if '案號' in url or 'ptt.cc' in url:
                continue
            src = code = None
            for s, pat in u_re:
                m = re.search(pat, url)
                if m:
                    src, code = s, m.group(1)
                    break
            if not src:
                continue
            key = src + ':' + code
            addr = next((x for x in fields if ('區' in x or '巷' in x or '里' in x) and x != fields[0]), '')
            price = None
            pm = re.match(r'^\s*([\d,]+)\s*(萬|元)', fields[0])
            if pm:
                price = int(pm.group(1).replace(',', ''))
            area = None
            am = next((re.search(r'([\d.]+)坪', x) for x in fields if '坪' in x), None)
            if am:
                area = float(am.group(1))
            fl = next((x for x in fields if re.match(r'^\s*\d+\s*/\s*\d+\s*[Ff]?\s*$', x) or re.match(r'^\s*\d+\s*[樓F]', x)), '')
            g = reg.get(key)
            if g is None:
                reg[key] = {'key': key, 'src': src, 'id': code, 'kind': ('車' if '車' in src else ('售' if '售' in src else '租')),
                            'url': url if 'buy.591' not in url else url591sale(code),
                            'addr': addr, 'price': price, 'first_seen': d, 'last_seen': d,
                            'status': 'seed', 'miss_streak': 0, 'closed': 0, 'in_report': 1,
                            'p': p4(src, code, addr, area, fl)}
            else:
                g['last_seen'] = max(g.get('last_seen', ''), d)
                g['in_report'] = 1
                if not g.get('addr') and addr:
                    g['addr'] = addr
                if (not (g.get('p') or {}).get('base')) or (not (g.get('p') or {}).get('area')):
                    g['p'] = p4(src, code, addr, area, fl)

seed_from_reports()

# ── 佐證：591/信義逐件查現況（只在缺件時查，量小） ──
_floor_gone = {str(d['id']): 1 for d in jl(D + 'rent_floor.jsonl') if d.get('gone')}

def evidence(rec):
    src, i = rec['src'], rec['id']
    try:
        if src == '591售':
            d = _det.get(i) or {}
            if d.get('qztry') and not d.get('addr') and not d.get('qz'):
                return '591詳情 ware 空'
            r = http_get('https://bff-house.591.com.tw/v1/web/sale/detail?id=' + i, timeout=15)
            j = r.json()
            w = j.get('ware') or (j.get('data') or {}).get('ware') or {}
            if not (w.get('address') or w.get('area')):
                return '591詳情 ware 空'
            return None
        if src == '591租':
            if _floor_gone.get(i):
                return '591 行動頁 404'
            r = http_get('https://m.591.com.tw/v2/rent/' + i, timeout=15,
                         headers={'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'})
            if r.status_code == 404 or '不存在' in r.text[:400]:
                return '591 行動頁 404'
            return None
        if src in ('信義售', '信義租'):
            r = http_get(rec['url'], timeout=15)
            if r.status_code == 404 or '找不到' in r.text[:600] or '已成交' in r.text[:600] or '已售出' in r.text[:600]:
                return '信義頁 %s（404/已成交）' % r.status_code
            return None
    except Exception:
        return None
    return None

# ── 比對 ──
relist_pool = [dict(v, key=k) for k, v in cur.items()]
now = []
for key, r in cur.items():
    g = reg.get(key)
    if g is None:
        g = {'key': key, 'first_seen': TODAY}
        reg[key] = g
    was_off = g.get('status') in ('off', 'relisted', 'missing', 'seed')
    g.update({'src': r['src'], 'id': r['id'], 'kind': r['kind'], 'url': r['url'], 'addr': r['addr'],
              'price': r['price'], 'p': r['p'], 'last_seen': TODAY, 'status': 'listed',
              'miss_streak': 0, 'closed': g.get('closed', 0)})
    g.setdefault('first_seen', TODAY)
    if was_off and key != g.get('self'):
        g['back'] = TODAY
    now.append(key)

confirmed, pending, relisted, off_none = [], [], [], []
for key, g in reg.items():
    if key in now or g.get('closed') or g.get('status') == 'closed':
        continue
    ev = evidence(g) if g['src'] in ('591售', '591租', '信義售', '信義租') else None
    if ev:
        g['ev'] = ev
        # 重掛搜尋：同物理鍵的其他現池件
        hits = []
        for c in relist_pool:
            if c['key'] == key:
                continue
            mm = is_same(g['p'], c['p'])
            if mm:
                hits.append({'key': c['key'], 'url': c['url'], 'price': c['price'],
                             'addr': c['addr'], 'via': mm})
        g['miss_streak'] = g.get('miss_streak', 0) + 1
        g.setdefault('off_since', TODAY)
        if g['src'] == 'PTT售':
            g['status'] = 'missing'
            pending.append(key)
            continue
        if not g.get('in_report'):    # 從未出現在報告＝非「曾列出」，只掛列不宣告下架
            g['status'] = 'missing'
            pending.append(key)
            continue
        g['relist'] = hits
        confirmed.append(key)
        if hits:
            g['status'] = 'relisted'
            relisted.append(g)
        else:
            g['status'] = 'off'
            off_none.append(g)
    else:
        g['miss_streak'] = g.get('miss_streak', 0) + 1
        if g['miss_streak'] >= 2 and g['src'] == '永慶售' and g.get('in_report'):
            g['status'] = 'off'
            g.setdefault('off_since', TODAY)
            g['relist'] = []
            off_none.append(g)
            confirmed.append(key)
        else:
            g['status'] = 'missing'
            pending.append(key)

# 已宣告 off 的舊件：每期重掃重掛（可能之後才出現新刊登）
for g in reg.values():
    if g.get('status') == 'off' and g['key'] not in confirmed and not g.get('closed'):
        hits = [c for c in relist_pool if c['key'] != g['key'] and is_same(g['p'], c['p'])]
        if hits:
            g['status'] = 'relisted'
            g['relist'] = [{'key': c['key'], 'url': c['url'], 'price': c['price'],
                            'addr': c['addr'], 'via': is_same(g['p'], c['p'])} for c in hits]
            relisted.append(g)

with open(WLF, 'w', encoding='utf-8') as f:
    for g in reg.values():
        f.write(json.dumps(g, ensure_ascii=False) + '\n')

st = {'date': TODAY,
      'total': len(reg),
      'listed': len(now),
      'relisted': [{k: g.get(k) for k in ('key', 'addr', 'price', 'off_since', 'ev', 'relist', 'back')} for g in relisted],
      'off_none': [{k: g.get(k) for k in ('key', 'addr', 'price', 'off_since', 'ev')} for g in off_none if g.get('off_since') == TODAY],
      'off_carry': [g['key'] for g in reg.values() if g.get('status') == 'off' and g.get('off_since') != TODAY and not g.get('closed')],
      'pending': [k for k in pending if reg[k].get('in_report')],
      'pool_hold': len([k for k in pending if not reg[k].get('in_report')])}
json.dump(st, open(OUTF, 'w', encoding='utf-8'), ensure_ascii=False)
print('watch: registry %s 在刊登 %s 下架有重掛 %s 下架未見重掛 %s 待複核 %s' % (
    st['total'], st['listed'], len(st['relisted']), len(off_none), len(pending)))
