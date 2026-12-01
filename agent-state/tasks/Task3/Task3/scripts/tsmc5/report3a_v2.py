# 任務3A 報告 v3（Ed 11-01 改版）：每市拆兩檔、全項目清單（禁表格，手機閱讀）、
# 實價／出租案件附原始資料連結（實價＝案號＋內政部系統檢索入口；出租＝591 詳情連結）。
# 輸出：~/HousePurchase/任務3A-{市}-台積電近距-{date}.md（B 組 BS/BC）
#       ~/HousePurchase/任務3A-{市}-獲利空間-{date}.md（A 組 30）
import json, os, re, datetime
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
TGT = json.load(open(f'{B}/targets3a.json'))
RAW = json.load(open(f'{B}/match3a_raw.json'))
TODAY = datetime.date.today().isoformat()
FAB = {'台南市': '14廠(善化南科)・18廠(安定南科)・6廠(南科台南園區)', '高雄市': '22廠(楠梓園區)'}
LVR_URL = 'https://lvr.land.moi.gov.tw/'

# Ed 11-01：台積電類一律兩分類——套房類(1房,含1房1廳/1房無廳/開放式) vs 兩房以上類
def is_studio(x):
    lay = (x.get('lay') or '').strip()
    return bool(re.match(r'^1房', lay)) or '開放' in lay

def esc(s):
    s = (s or '—').translate(str.maketrans('０１２３４５６７８９', '0123456789'))
    s = s.replace('臺', '台').replace('整层', '整層').replace('楼', '樓').replace('厅', '廳')
    return s.replace('|', '／').replace('\n', ' ').strip()

def fmt_ping(x): return f'{x:,.1f}' if x else '—'
def fmt_km(c):
    if c.get('km') is None: return '同區'
    return (f"{c['km']:.2f} km" if c.get('km_src') == '門牌' else f"≈{c['km']:.2f} km")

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
    L = [f'# 任務3A {city}・{kind}（{n} 間｜{TODAY}）', '']
    L.append('> 資料源：591 中古屋全量掃描（≤2,000萬，電梯大樓/華廈/透天）；實價基準＝實價登錄近12個月各區×型態中位單價；獲利比率＝開價單價÷區域中位實價（<1＝低於行情）。')
    L.append('> ⚠️ 口徑：591 開價單價以【使用坪】計、實價成交單價以【建物登記坪】計，系統性差約 1.2–1.4 倍，比率<1 屬保守偏嚴。出租皆為 591 在租盤使用坪口徑，互相可比。')
    L.append(f'> 實價案件檢閱方式：每筆附【案號】，至內政部實價登錄系統 {LVR_URL} 「案號查詢」輸入即可調出原始登記資料。出租案件附 591 原始刊登連結。')
    if kind.startswith('台積電近距'):
        L.append(f'> 範圍定義（共同任務A）：標的落在 {FAB[city]} 任一廠「中心＝OSM 廠區多邊形質心、四方各推 3 公里之矩形界定域」內；域內不足如實列全部。')
        L.append('> 距離口徑：物件坐標＝內政部門牌資料庫門牌級定位（無門牌級退為巷弄/道路質心，標≈）；距廠＝至最近廠區中心直線。')
        L.append('> 分類（Ed 指定）：套房類＝格局 1 房（含 1房1廳、1房無廳、開放式）；兩房以上類＝其餘。')
    L.append('')
    return L

def fmt_lay(s):
    s = esc(s)
    m = re.match(r'^(\d)(\d)廳?$', s)
    return f'{m.group(1)}房{m.group(2)}廳' if m else s

def overview(items, codes, with_km, title):
    L = [f'## {title}', '']
    if not items:
        L.append('（無符合標的）'); L.append(''); return L
    for code, x in zip(codes, items):
        head = f"- **{code}**｜{x['district']}｜{esc((x.get('community') or x['name'])[:16])}｜{x['typ']}・{esc(x.get('lay','—'))}｜{x['price']:,.0f} 萬・{fmt_ping(x['ping'])} 坪・比率 {x['ratio']:.2f}"
        if with_km and x.get('km') is not None:
            head += f"｜距{x.get('km_at','廠')} {x['km']} km"
        L.append(head)
    L.append('')
    return L

def block(code, t, with_km):
    L = []
    nm = esc((t.get('community') or t['name'])[:20])
    L.append(f"## {code}｜{nm}（{t['district']}）")
    L.append('')
    L.append(f"- 地址：{esc(t.get('addr') or t.get('street'))}")
    L.append(f"- {t['typ']}｜格局 {fmt_lay(t.get('lay'))}｜樓層 {esc(t.get('floor','—'))}｜屋齡 {esc(t.get('age','—'))}")
    L.append(f"- 開價 {t['price']:,.0f} 萬｜{fmt_ping(t['ping'])} 坪｜開價單價 {t['unit']:.2f} 萬/坪｜區中位實價 {t['med']} 萬/坪｜**比率 {t['ratio']:.2f}**")
    if with_km and t.get('km') is not None:
        knm = t.get('km_note', '')
        lvl = t.get('geo_src', '—') + (f"・{knm}" if knm and '界定域' not in knm else '')
        L.append(f"- 距{t.get('km_at','廠')} {t['km']} km（定位層級：{lvl}）—共同任務A ±3km 界定域內")
    L.append(f"- 591 原始刊登：{t['url']}")
    L.append('')
    # 實價
    top = sale_top(t)
    L.append('**附近實價登錄買賣**（2021年後・同區同性質・依與標的距離排名）')
    L.append('')
    if not top:
        L.append('- （同區同性質 2021 年後無符合坪數的成交紀錄）')
        L.append('')
    for j, c in enumerate(top, 1):
        diff = (c['unit'] / t['unit'] - 1) * 100 if c.get('unit') else None
        line = (f"{j}. {fmt_km(c)}｜{(c.get('date') or '—')[:7]}｜{esc(c['addr'][:30])}｜{fmt_ping(c['ping'])} 坪｜"
                f"{c['price'] / 10000:,.0f} 萬（{c['unit']:.2f} 萬/坪")
        if diff is not None: line += f"，vs 開價 {diff:+.0f}%"
        line += f"）｜{c.get('typ','—')}・{fmt_lay(c.get('lay'))}"
        L.append(line)
        no = (c.get('no') or '').strip()
        if no:
            L.append(f"   案號 {no}｜檢索：{LVR_URL}")
    L.append('')
    # 出租
    rc, rtop = rent_top(t)
    sup = t['supply']
    want = rc[0]['want'] if rc else '整層'
    L.append('**附近出租比較**（591 在租盤・使用坪口徑）')
    L.append('')
    L.append(f"- 供給量：全市 {sup['dist_total']:,} 件｜本區 {sup['dist']:,} 件｜同路段 {sup['same_road']:,} 件｜同房型（目標『{want}』）{sup['floor_class']:,} 件｜本區近12月實價租賃成交 {sup['rent_deals12']['dist']:,} 件（同路段 {sup['rent_deals12']['road']} 件）")
    if not rtop:
        L.append('- （591 在租盤中無同路段/近坪數可比較案件）')
        L.append('')
    else:
        for j, c in enumerate(rtop, 1):
            sim = []
            if c['same']: sim.append('同路段')
            if not c['penalty']: sim.append('同房型')
            nm2 = ''
            m = re.search(r'([^|-]+)-(?:大樓|華廈|公寓|透天)', c.get('txt') or '')
            if m: nm2 = esc(m.group(1).strip())[-12:] + '｜'
            L.append(f"{j}. {fmt_km(c)}｜{nm2}{c['cls']}・{esc(c['lay'])}｜{fmt_ping(c['ping'])} 坪｜**{c['rent']:,} 元/月**（{c['rent']/c['ping']:,.0f} 元/坪）｜{'、'.join(sim) or '僅同區'}")
            L.append(f"   https://rent.591.com.tw/rent-detail-{c['cid']}.html")
        mp = sum(c['rent'] / c['ping'] for c in rtop) / len(rtop)
        est = mp * t['ping']
        L.append(f"- 同性質平均每坪租金 {mp:,.0f} 元 → 標的 {fmt_ping(t['ping'])} 坪約可收 **{est:,.0f} 元/月**（租金報酬率≈{est / t['price'] / 10000 * 12 * 100:.2f}%／年）")
        L.append('')
    return L

os.makedirs(D('~/HousePurchase'), exist_ok=True)
for city in ['台南市', '高雄市']:
    prof = TGT[city]['profit30']
    near = TGT[city]['tsmc10']
    studios = [x for x in near if is_studio(x)]
    bigs = [x for x in near if not is_studio(x)]
    raw = RAW[city]
    tmap = {x['id']: x for grp in ('profit30', 'tsmc10') for x in TGT[city][grp]}
    raw = {city: {grp: [{**tmap.get(t['id'], {}), **t} for t in lst]
                  for grp, lst in RAW[city].items()}}[city]
    raw_near = raw['tsmc10']
    raw_studios = [t for t in raw_near if is_studio(t)]
    raw_bigs = [t for t in raw_near if not is_studio(t)]

    # ── 台積電近距檔 ──
    L = header(city, '台積電近距（±3km 界定域）', len(near))
    L.append(f"套房類 {len(studios)} 間（編號 BS）；兩房以上類 {len(bigs)} 間（編號 BC）。")
    L.append('')
    L += overview(studios, [f'BS{i:02d}' for i in range(1, len(studios) + 1)], True, '標的一覽・套房類（BS）')
    L += overview(bigs, [f'BC{i:02d}' for i in range(1, len(bigs) + 1)], True, '標的一覽・兩房以上類（BC）')
    for i, t in enumerate(raw_studios, 1):
        L += block(f'BS{i:02d}', t, True)
    for i, t in enumerate(raw_bigs, 1):
        L += block(f'BC{i:02d}', t, True)
    if not near:
        L.append('（界定域內暫無符合標的）')
    out1 = D(f'~/HousePurchase/任務3A-{city}-台積電近距-{TODAY}.md')
    open(out1, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', out1, len('\n'.join(L)), 'chars')

    # ── 獲利空間檔 ──
    L = header(city, '最有獲利空間', len(prof))
    L.append('> 排序＝獲利比率（開價單價÷區中位實價）由低到高。本檔不量台積電距離。')
    L.append('')
    L += overview(prof, [f'A{i:02d}' for i in range(1, len(prof) + 1)], False, '標的一覽（比率由低到高）')
    for i, t in enumerate(raw['profit30'], 1):
        L += block(f'A{i:02d}', t, False)
    out2 = D(f'~/HousePurchase/任務3A-{city}-獲利空間-{TODAY}.md')
    open(out2, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', out2, len('\n'.join(L)), 'chars')
