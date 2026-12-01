# 任務3A 報告 v3（Ed 11-01）：輸出 .txt 純文字（禁 markdown／表格），每市兩檔：
#   ~/HousePurchase/任務3A-{市}-台積電近距-{date}.txt（B 組 BS/BC）
#   ~/HousePurchase/任務3A-{市}-獲利空間-{date}.txt（A 組 30）
# 資料邏輯同 v2：實價附案號＋lvr 檢索入口、出租附 591 原始連結。
import json, os, re, datetime
D = os.path.expanduser
B = D('~/Task3/data/tsmc5')
TGT = json.load(open(f'{B}/targets3a.json'))
RAW = json.load(open(f'{B}/match3a_raw.json'))
# 坪數修正（Ed 11-03）：591 列表頁坪數＝使用坪數（如茄萣透天 20.62），一律改以詳情頁「權狀坪數」(hid_area) 為準，
# 開價單價與比率隨之重算；權狀取得失敗者保留原值並於報告底部註記。
import ast
AREA = json.load(open(f'{B}/area3a.json'))
_noarea = []
# Ed 11-03 規則：比率分母＝附近（2km內、同建物形態、近3年）實價中位，行政區中位停用；無足夠同型參考→不列比率
R2 = {(e['id'], c): e for c in RAW for g in RAW[c] for e in RAW[c][g]}
for _city, _grp in TGT.items():
    if not isinstance(_grp, dict):
        continue
    for _k in ('profit30', 'tsmc10'):
        for _x in _grp.get(_k, []):
            _a = (AREA.get(_x.get('url')) or [None])[0]
            if _a:
                _x['ping'] = _a
                _x['unit'] = round(_x['price'] / _a, 2)
            else:
                _noarea.append(_x)
            _e = R2.get((_x.get('id'), _city)) or {}
            _x['med'] = _e.get('med2')
            _x['ratio'] = round(_x['unit'] / _x['med'], 3) if _x['med'] and _x.get('unit') else None
            _x['n2'] = _e.get('n2')
print('area patched:', sum(len(g.get(k, [])) for g in TGT.values() for k in ('profit30', 'tsmc10')) - len(_noarea), 'missing:', len(_noarea))
TODAY = datetime.date.today().isoformat()
FAB = {'台南市': '14廠(善化南科)・18廠(安定南科)・6廠(南科台南園區)', '高雄市': '22廠(楠梓園區)'}
LVR_URL = 'https://lvr.land.moi.gov.tw/'

# 台積電近距定義（Ed 11-03 修訂）：廠區中心質心為圓心、半徑 3km 圓，圓內始列入；距離量至廠區中心
import math
_FBS = json.load(open(D('~/共同任務A/fab_bounds.json')))
_FABK = {'台南市': ('14廠（善化・南科）', '18廠（安定・南科）'), '高雄市': ('22廠（楠梓科技產業園區）',)}

def _hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 6371 * 2 * math.asin(math.sqrt(x))

def fab_inbox(x, city):
    """台積電近距（Ed 11-03 定案）：廠區中心為圓心、半徑3km 圓內 → (廠名短, 至中心km)；圓外/無法定位 → None"""
    if not x.get('latlng'):
        return None
    best = None
    for f in _FBS.get(city, []):
        if f['fab'] in _FABK.get(city, ()):
            raw = _hav(tuple(x['latlng']), (float(f['lat']), float(f['lon'])))
            if raw <= 3.0:
                v = round(raw, 1)
                if best is None or v < best[1]:
                    best = (f['fab'].split('（')[0], v)
    return best

def kmstr(k):
    return f'距{k[0]}中心 {k[1]} km'

def glink(addr):
    from urllib.parse import quote
    addr = (addr or '').translate(str.maketrans('０１２３４５６７８９', '0123456789')).strip()
    return 'https://www.google.com/search?q=' + quote(f'"{addr}" 實價登錄')


def is_studio(x):
    lay = (x.get('lay') or '').strip()
    return bool(re.match(r'^1房', lay)) or '開放' in lay

def esc(s):
    s = (s or '—').translate(str.maketrans('０１２３４５６７８９', '0123456789'))
    s = s.replace('臺', '台').replace('整层', '整層').replace('楼', '樓').replace('厅', '廳')
    return s.replace('|', '｜').replace('\n', ' ').strip()

def fmt_ping(x): return f'{x:,.1f}' if x else '—'
def fmt_km(c):
    if c.get('km') is None: return '同區'
    return f"{c['km']:.2f} km"

def fmt_lay(s):
    s = esc(s)
    m = re.match(r'^(\d)(\d)廳?$', s)
    return f'{m.group(1)}房{m.group(2)}廳' if m else s

def sale_top(t):
    cs = [c for c in t['sale_cands'] if c.get('price') and c.get('unit')]
    cs.sort(key=lambda c: c.get('date') or '', reverse=True)
    cs.sort(key=lambda c: c['km'] if c.get('km') is not None else 99)
    return cs[:3]

def rent_top(t):
    rc = list(t['rent_cands'])
    rc.sort(key=lambda c: (c['penalty'], c['km'] if c.get('km') is not None else 99,
                           abs(c['ping'] - t['ping'])))
    seen, rtop = set(), []
    for c in rc:
        if not (c.get('rent') and c.get('ping')): continue
        k = (c['road'], c['rent'], round(c['ping'], 1))
        if k in seen: continue
        seen.add(k); rtop.append(c)
        if len(rtop) == 3: break
    return rc, rtop

def header(city, kind, n):
    L = [f'任務3A {city}・{kind}（{n} 間｜{TODAY}）', '=' * 44, '']
    L.append('比較基準（Ed 11-03 修訂）：比率＝開價單價÷附近同類型近3年實價登錄中位（房屋取半徑2公里內同建物形態成交，不足放寬至3公里並註記；<3 件不列比率）。行政區中位數已停用。')
    L.append('掃描來源（Ed 11-19）：591＋信義房屋雙源；Ⓢ＝信義房屋掛牌（已排除與591重複者）。')
    L.append('')
    if kind == '台積電近距':
        L.append('台積電近距定義（Ed 11-03 定案）：以廠區中心座標為圓心、半徑3公里的圓形範圍，圓內始列入；所列距離為物件實際門牌坐標至廠區中心直線。')
        L.append('')
    return L

def overview(items, codes, with_km, title):
    L = [f'【{title}】']
    if not items:
        L.append('  （無符合標的）'); L.append(''); return L
    for code, x in zip(codes, items):
        head = (f"  {code}｜{x['district']}｜{esc((x.get('community') or x['name'])[:16])}｜"
                f"{x['typ']}・{fmt_lay(x.get('lay'))}｜{x['price']:,.0f} 萬・{fmt_ping(x['ping'])} 坪"
                + (f"・比率 {x['ratio']:.2f}" if x.get('ratio') is not None else "・參考不足"))
        if with_km and x.get('_ek') is not None:
            head += f"｜{kmstr(x['_ek'])}"
        L.append(head)
    L.append('')
    return L

def block(code, t, with_km):
    L = []
    nm = esc((t.get('community') or t['name'])[:20])
    L.append('-' * 44)
    L.append(f'【{code}】{nm}（{t["district"]}）' + ('Ⓢ' if t.get('sinyi') else ''))
    L.append('-' * 44)
    L.append(f'  地址：{esc(t.get("addr") or t.get("street"))}')
    L.append(f"  {t['typ']}｜格局 {fmt_lay(t.get('lay'))}｜樓層 {esc(t.get('floor','—'))}｜屋齡 {esc(t.get('age','—'))}")
    if t.get('med'):
        L.append(f"  開價 {t['price']:,.0f} 萬｜{fmt_ping(t['ping'])} 坪｜開價單價 {t['unit']:.2f} 萬/坪｜附近同型實價中位 {t['med']} 萬/坪（{t.get('n2', '—')} 件）｜比率 {t['ratio']:.2f}")
    else:
        L.append(f"  開價 {t['price']:,.0f} 萬｜{fmt_ping(t['ping'])} 坪｜開價單價 {t['unit']:.2f} 萬/坪｜附近同型參考不足（2km內同型 <3 件），未列比率")
    if with_km and t.get('_ek') is not None:
        L.append(f"  {kmstr(t['_ek'])}")
    L.append(f"  {'信義房屋 原始刊登' if t.get('sinyi') else '591 原始刊登'}：{t['url']}")
    L.append('')
    top = sale_top(t)
    L.append(f'  〔附近實價登錄買賣〕（{t.get("sale_lv") or "2km內同型"}・近3年・最近距離排序）')
    if not top:
        L.append('    （附近無成交紀錄）')
    for j, c in enumerate(top, 1):
        diff = (c['unit'] / t['unit'] - 1) * 100 if c.get('unit') else None
        line = (f"    {j}. {fmt_km(c)}｜{(c.get('date') or '—')[:7]}｜{esc(c['addr'][:30])}｜{fmt_ping(c['ping'])} 坪｜"
                f"{c['price'] / 10000:,.0f} 萬（{c['unit']:.2f} 萬/坪")
        if diff is not None: line += f"，vs 開價 {diff:+.0f}%"
        line += f"）｜{c.get('typ','—')}・{fmt_lay(c.get('lay'))}"
        L.append(line)
        no = (c.get('no') or '').strip()
        if no:
            L.append(f"       案號 {no}｜直連：{glink(c['addr'])}")
    L.append('')
    rc, rtop = rent_top(t)
    sup = t['supply']
    want = rc[0]['want'] if rc else '整層'
    L.append('  〔附近出租案件〕')
    L.append(f"    供給量：全市 {sup['dist_total']:,} 件｜本區 {sup['dist']:,} 件｜同路段 {sup['same_road']:,} 件｜同房型 {sup['floor_class']:,} 件｜本區近12月租賃成交 {sup['rent_deals12']['dist']:,} 件（同路段 {sup['rent_deals12']['road']} 件）")
    if not rtop:
        L.append('    （附近無出租案件）')
    else:
        for j, c in enumerate(rtop, 1):
            sim = []
            if c['same']: sim.append('同路段')
            if not c['penalty']: sim.append('同房型')
            nm2 = ''
            m = re.search(r'([^|-]+)-(?:大樓|華廈|公寓|透天)', c.get('txt') or '')
            if m: nm2 = esc(m.group(1).strip())[-12:] + '｜'
            L.append(f"    {j}. {fmt_km(c)}｜{nm2}{c['cls']}・{esc(c['lay'])}｜{fmt_ping(c['ping'])} 坪｜{c['rent']:,} 元/月（{c['rent']/c['ping']:,.0f} 元/坪）｜{'、'.join(sim) or '僅同區'}")
            L.append(f"       https://rent.591.com.tw/rent-detail-{c['cid']}.html")
        mp = sum(c['rent'] / c['ping'] for c in rtop) / len(rtop)
        est = mp * t['ping']
        L.append(f"    ▸ 同性質平均每坪租金 {mp:,.0f} 元 → 標的（權狀 {fmt_ping(t['ping'])} 坪）約可收 {est:,.0f} 元/月（租金報酬率≈{est / t['price'] / 10000 * 12 * 100:.2f}%／年；注意：出租池每坪租金為使用坪數基準，本估算偏樂觀）")
    L.append('')
    return L

os.makedirs(D('~/HousePurchase'), exist_ok=True)
AREA_NOTE = ('※ 坪數口徑（Ed 11-03 修正）：本檔坪數一律為「權狀坪數」（取自 591 詳情頁），開價單價＝開價÷權狀坪數。'
             '少數已下架無法驗證權狀者保留列表坪數並以下列註記標示。')
def area_note(items):
    bad = [x for x in items if x in _noarea]
    if not bad:
        return []
    return ['※ 以下物件刊登已下架、權狀坪數無法驗證，坪數為列表使用坪數（單價／比率僅供參考）：',
            *['   - ' + esc((x.get('community') or x.get('name') or '')[:16]) + '（' + x['district'] + '）' for x in bad], '']
for city in ['台南市', '高雄市']:
    prof = sorted(TGT[city]['profit30'], key=lambda x: x['ratio'] if x.get('ratio') is not None else 9)
    near = TGT[city]['tsmc10']
    for x in prof + near:
        x['_ek'] = fab_inbox(x, city)
    # 資格篩選：超出廠區中心3km圓或無法定位 → 不列入台積電近距檔
    near = sorted([x for x in near if x.get('_ek') is not None], key=lambda x: x['_ek'][1])
    studios = [x for x in near if is_studio(x)]
    bigs = [x for x in near if not is_studio(x)]
    raw = RAW[city]
    tmap = {x['id']: x for grp in ('profit30', 'tsmc10') for x in TGT[city][grp]}
    raw = {city: {grp: [{**tmap.get(t['id'], {}), **t} for t in lst]
                  for grp, lst in RAW[city].items()}}[city]
    raw_near = raw['tsmc10']

    L = header(city, '台積電近距', len(near))
    L.append(AREA_NOTE); L.append('')
    L += area_note(near)
    L.append(f"套房類 {len(studios)} 間；兩房以上類 {len(bigs)} 間。")
    L.append('')
    L += overview(studios, [f'BS{i:02d}' for i in range(1, len(studios) + 1)], True, '標的一覽・套房類（BS）')
    L += overview(bigs, [f'BC{i:02d}' for i in range(1, len(bigs) + 1)], True, '標的一覽・兩房以上類（BC）')
    # 細節區必須與一覽用同一份「圓內篩選＋排序」清單，以 id 對照補上實價/出租資料（Ed 11-03：BC02 錯置修復）
    rawmap = {t['id']: t for t in raw['profit30'] + raw_near}
    for i, x in enumerate(studios, 1):
        t = {**rawmap.get(x['id'], {}), **x, '_ek': x['_ek']}
        L += block(f'BS{i:02d}', t, True)
    for i, x in enumerate(bigs, 1):
        t = {**rawmap.get(x['id'], {}), **x, '_ek': x['_ek']}
        L += block(f'BC{i:02d}', t, True)
    if not near:
        L.append('（無符合標的）')
    out1 = D(f'~/HousePurchase/任務3A-{city}-台積電近距-{TODAY}.txt')
    open(out1, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', out1, len('\n'.join(L)), 'chars')

    L = header(city, '最有獲利空間', len(prof))
    L.append(AREA_NOTE); L.append('')
    L += area_note(prof)
    L += overview(prof, [f'A{i:02d}' for i in range(1, len(prof) + 1)], False, '標的一覽（比率由低到高）')
    for i, x in enumerate(prof, 1):
        t = {**rawmap.get(x['id'], {}), **x}
        L += block(f'A{i:02d}', t, False)
    out2 = D(f'~/HousePurchase/任務3A-{city}-獲利空間-{TODAY}.txt')
    open(out2, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', out2, len('\n'.join(L)), 'chars')
