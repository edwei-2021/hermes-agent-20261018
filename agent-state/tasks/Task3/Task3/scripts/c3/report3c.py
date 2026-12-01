# 任務3C 報告產生器（純文字 txt，3A 格式紀律：禁表格/禁markdown；建地類＋農林漁牧其他兩類分開）
# 輸出 ~/HousePurchase/任務3C-<市>-獲利空間-<date>.txt ＋ 任務3C-<市>-台積電近距-<date>.txt
import json, os, sys, math, urllib.parse

D = lambda p: os.path.expanduser(p)
B = os.path.dirname(os.path.abspath(__file__))
SRC = D('~/Task3/data/scan_land_1104')
FABS = json.load(open(D('~/共同任務A/fab_bounds.json')))

def hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0] - a[0]) * p / 2) ** 2 + math.cos(a[0]) * math.cos(b[0]) * math.sin((b[1] - a[1]) * p / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))

def gsearch(addr):
    q = urllib.parse.quote(f'"{addr}" 實價登錄')
    return f'https://www.google.com/search?q={q}'

def ymd_s(y):
    return f'{y//10000+1911}-{y%10000//100:02d}'

def roc(y):
    return y // 10000 + 1911

# ── 信義房屋土地增量附錄（Ed 11-19 雙源規則；信義代號＝永久識別號） ──
def sinyi_land_appendix(city, p1, p2, fabdist=None):
    import sys as _s
    _s.path.insert(0, D('~/Task3/scripts/sinyi'))
    from sinyi_load import load as _sy
    _s.path.insert(0, D('~/Task3/scripts/tsmc5'))
    if fabdist is None:
        fabdist = fab_dist
    lines = []
    ppath = f'{D("~/Task3/data/sinyi")}/{city}_sale.jsonl'
    if not os.path.exists(ppath):
        lines = ['【信義房屋土地增量】本市場信義池未掃描（先跑 scripts/sinyi/sinyi_scan.py ' + city + '）']
        for p in (p1, p2):
            open(p, 'a').write('\n' + '\n'.join(lines) + '\n')
        return 0
    raw = [json.loads(l) for l in open(f'{SRC}/{city}.jsonl')] if os.path.exists(f'{SRC}/{city}.jsonl') else []
    land = [r for r in _sy(city, 'sale', pool591_rows=raw, keep_all=True)
            if r.get('build_purpose') == '土地' and (r.get('price') or 0) <= 1500 and not r['_overlap591']]
    try:
        from doorlib import DoorDB
        db = DoorDB()
    except Exception:
        db = None
    rows = []
    for r in sorted(land, key=lambda x: x['price']):
        ll = None
        if db and r.get('address'):
            try:
                g = db.geo(r['address'])
                ll = (g[0], g[1]) if g else None
            except Exception:
                ll = None
        unit = r.get('land_unit') or (round(r['price'] / r['area'], 1) if r.get('area') else None)
        u = f'{unit} 萬/坪' if unit else '單價詳洽'
        uz = ('｜' + r['land_use']) if r.get('land_use') else ''
        d, fab = fabdist(city, ll) if (ll and fabdist) else (None, '')
        rows.append((d, f"SINYI-{r['code']}｜{r['address']}｜{r['price']:,.0f} 萬・{(r.get('area') or 0):,.1f} 坪・{u}{uz}"
                        + (f"｜距廠區 {fab} {d:.1f}km" if d is not None else '') + f"｜{r['url']}"))
    blk = ['【信義房屋土地增量（已排除與 591 重複；開價 ≤1500 萬）】']
    rows_sorted = sorted(rows, key=lambda x: x[0] if x[0] is not None else 99)
    blk += ['  ' + t for _, t in rows_sorted] or ['  （無）']
    blk3 = ['【信義房屋土地增量・廠區 3km 圓內】'] + ['  ' + t for d_, t in rows_sorted if d_ is not None and d_ <= 3.0] or ['  （無）']
    open(p1, 'a').write('\n' + '\n'.join(blk) + '\n')
    open(p2, 'a').write('\n' + '\n'.join(blk3) + '\n')
    return len(rows)

def load(city):
    rows = {json.loads(l)['url']: json.loads(l) for l in open(f'{SRC}/{city}.jsonl')}
    cands = json.load(open(f'{B}/cands3c.json'))[city]
    detail = json.load(open(f'{B}/detail3c.json'))
    near = json.load(open(f'{B}/near3c.json'))[city]
    items = {}
    for grp in ('A', 'B'):
        for r in cands[grp]:
            url = r['url']
            det = detail.get(url)
            nr = near.get(url)
            if not det or not nr: continue
            it = items.setdefault(url, {'url': url, 'grp': set()})
            it['grp'].add(grp)
            it['city'] = city
            it['dist'] = r['dist']
            it['loc'] = r['loc']
            it['title'] = r['title']
            it['price'] = r['price']
            it['ping'] = det.get('ping') or r['ping']
            it['unit'] = round(it['price'] / it['ping'], 2) if it['ping'] else None
            it['ltype'] = det.get('ltype') or r.get('ltype') or ''
            it['zone'] = det.get('zone') or ''
            it['duan'] = det.get('duan') or ''
            it['ll'] = det.get('ll')
            it['side'] = nr['side']
            it['med'] = nr['med']; it['n'] = nr['n']; it['lv'] = nr['lv']; it['top3'] = nr['top3']
            if it['unit'] and nr['med']:
                it['ratio'] = round(it['unit'] / nr['med'], 2)
    return items

def fab_dist(city, ll):
    best = None
    for f in FABS[city]:
        d = hav(ll, (f['lat'], f['lon']))
        if best is None or d < best[0]: best = (d, f['fab'])
    return best

def fmt_side_blocks(L, items, num_pre, with_km=False, title_map=None):
    """一覽＋細節，依 side 兩類分開。items 已排序。"""
    order = [('B', '建地類', num_pre[0]), ('O', '農林漁牧其他', num_pre[1])]
    for side, label, pre in order:
        sel = [t for t in items if t['side'] == side]
        L.append(f'【{label}】')
        if not sel:
            L.append('  （無符合標的）')
            L.append('')
            continue
        nums = {}
        for i, t in enumerate(sel, 1):
            nums[t['url']] = f'{pre}{i:02d}'
        L.append('')
        # 一覽
        for t in sel:
            extra = ''
            if with_km and t.get('km'):
                extra = f"・距{t['fab'].split('（')[0]} {t['km']:.1f}km"
            rt = f"比率 {t['ratio']}" if t.get('ratio') else '參考不足'
            L.append(f"  {nums[t['url']]}｜{t['dist']}｜{t['title'][:30]}｜{t['ltype']}｜{t['price']:,.0f} 萬・{t['ping']:,.1f} 坪・{rt}{extra}")
        L.append('')
        for t in sel:
            L += ['--------------------------------------------',
                  f"【{nums[t['url']]}】{t['title']}（{t['dist']}）",
                  '--------------------------------------------',
                  f"  位置：{t['city']}{t['dist']} {t['loc']}｜地段 {t['duan'] or '未標示'}｜使用分區：{t['zone'] or '未標示'}",
                  f"  土地類型：{t['ltype']}"]
            if with_km and t.get('km'):
                L.append(f"  距最近台積電廠區：{t['fab']} {t['km']:.1f}km")
            medpart = (f"同段實價中位 {t['med']} 萬/坪（{t['n']} 件）｜比率 {t['ratio']}"
                       if t.get('ratio') else f"同段參考不足（{t['n']} 件），不列比率")
            L.append(f"  開價 {t['price']:,.0f} 萬｜{t['ping']:,.1f} 坪｜開價單價 {t['unit']} 萬/坪｜{medpart}")
            L.append(f"  591 原始刊登：{t['url']}")
            if t['top3']:
                L += ['', '  〔同段同使用類別實價買賣〕（近3年・最新排序）']
                for i, q in enumerate(t['top3'], 1):
                    vs = ''
                    if t['unit']:
                        vs = f"，vs 開價 {round((q['unit'] - t['unit']) / t['unit'] * 100):+d}%"
                    addr = q['addr'] if q['addr'].startswith(t['city']) else t['city'] + t['dist'] + q['addr']
                    L.append(f"    {i}. {ymd_s(q['ymd'])}｜{addr}｜{q['ping']:,.1f} 坪｜{q['ping'] * q['unit']:,.0f} 萬（{q['unit']} 萬/坪{vs}）")
                    L.append(f"       案號 {q['id'] or '（無案號）'}｜直連：{gsearch(addr)}")
            L.append('')
    return L

def main(city, date):
    items = load(city)
    vals = list(items.values())
    # A 組：比率最低前 30（有比率）＋（不足則以參考不足補列至 30）
    A = sorted([t for t in vals if 'A' in t['grp'] and t.get('ratio')], key=lambda x: x['ratio'])[:30]
    if len(A) < 30:
        A += sorted([t for t in vals if 'A' in t['grp'] and not t.get('ratio')],
                    key=lambda x: x['price'])[:30 - len(A)]
    # B 組：廠中心 3km 圓內全部
    Bsel = []
    for t in vals:
        if 'B' not in t['grp'] or not t.get('ll'): continue
        d, fab = fab_dist(city, t['ll'])
        if d <= 3.0:
            t = dict(t); t['km'] = d; t['fab'] = fab
            Bsel.append(t)
    Bsel.sort(key=lambda x: x['km'])

    hdr = lambda name, n, note: [
        f'任務3C {city}・{name}（{n} 筆｜{date}）',
        '============================================', '',
        '比較基準：比率＝開價單價÷同段同使用類別近3年實價登錄中位（<3 件不列比率）。標的限開價 ≤1500 萬之正常銷售土地；持分／共有件不列入。',
        '坪數口徑：坪數取自 591 詳情頁登記面積，開價單價＝開價÷登記坪數。', '']
    p1 = D(f'~/HousePurchase/任務3C-{city}-獲利空間-{date}.txt')
    L = hdr('最有獲利空間', len(A), '') + ['【標的一覽・細節（比率由低到高，建地類／農林漁牧其他分開）】', '']
    A2 = sorted(A, key=lambda x: x['ratio'] if x.get('ratio') else 9e9)
    L = fmt_side_blocks(L, A2, ('J', 'N'))
    open(p1, 'w').write('\n'.join(L).rstrip() + '\n')

    p2 = D(f'~/HousePurchase/任務3C-{city}-台積電近距-{date}.txt')
    L = hdr('台積電近距（廠區中心3公里圓）', len(Bsel), '')
    L += ['【標的一覽・細節（距離由近到遠，建地類／農林漁牧其他分開）】', '']
    L = fmt_side_blocks(L, Bsel, ('BJ', 'BN'), with_km=True)
    open(p2, 'w').write('\n'.join(L).rstrip() + '\n')
    n_sy = sinyi_land_appendix(city, p1, p2)
    print('sinyi land appendix +', n_sy)
    print(p1, len(A), '筆')
    print(p2, len(Bsel), '筆')
    # 驗收：一覽行數＝細節區塊數
    import re
    for p, sel in ((p1, A2), (p2, Bsel)):
        txt = open(p).read()
        n_list = len(re.findall(r'^  (?:BJ|BN|J|N)\d{2}｜', txt, re.M))
        n_det = len(re.findall(r'^【(?:BJ|BN|J|N)\d{2}】', txt, re.M))
        print('CHECK', os.path.basename(p), 'list', n_list, 'detail', n_det, 'expect', len(sel))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if '-' not in a]
    date = next((a for a in sys.argv[1:] if '-' in a), '2026-11-04')
    for c in args:
        main(c, date)
