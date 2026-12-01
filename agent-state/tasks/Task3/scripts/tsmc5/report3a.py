# 任務3A 報告產生 v2：~/HousePurchase/任務3A-{市}-日期.md
# 修正：①表格前留空行（LINE/markdown 渲染要求）②A 組不列台積電距離 ③地址欄轉義
#       ④距離一律用官方門牌資料庫坐標（match3a 已算好 c['km']）
import json, os, re, datetime
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
TGT = json.load(open(f'{B}/targets3a.json'))
RAW = json.load(open(f'{B}/match3a_raw.json'))
TODAY = datetime.date.today().isoformat()
FAB = {'台南市': '14廠(善化南科)・18廠(安定南科)・6廠(南科台南園區)', '高雄市': '22廠(楠梓園區)'}
# Ed 11-01：B 組分兩類——套房類(1房,含1房1廳/1房無廳/開放式) vs 兩房以上類。未來台積電類一律採此分類。
def is_studio(x):
    lay = (x.get('lay') or '').strip()
    return bool(re.match(r'^1房', lay)) or '開放' in lay

def esc(s):
    s = (s or '—').translate(str.maketrans('０１２３４５６７８９', '0123456789'))
    s = s.replace('臺', '台').replace('整层', '整層').replace('楼', '樓').replace('厅', '廳').replace('房', '房')
    return s.replace('|', '／').replace('\n', ' ')
def fmt_ping(x): return f'{x:,.1f}' if x else '—'
def fmt_km(c):
    if c.get('km') is None: return '同區'
    return (f"{c['km']:.2f}km" if c.get('km_src') == '門牌' else f"≈{c['km']:.2f}km")

lines_by_city = {}
for city in ['台南市', '高雄市']:
    L = []
    prof = TGT[city]['profit30']; near = TGT[city]['tsmc10']
    studios = [x for x in near if is_studio(x)]
    bigs = [x for x in near if not is_studio(x)]
    L.append(f'# 任務3A {city}｜最有獲利空間 {len(prof)} 間＋台積電近距（±3km 界定域）{len(near)} 間（{TODAY}）')
    L.append('')
    L.append('> 資料源：591 中古屋全量掃描（≤2,000萬，電梯大樓/華廈/透天）；實價基準＝實價登錄近12個月各區×型態中位單價；獲利比率＝開價單價÷區域中位實價（<1 代表低於行情）。')
    L.append(f'> B 組定義（共同任務A）：標的須落在 {FAB[city]} 任一廠「中心＝OSM 廠區多邊形質心，向四方各推 3 公里直線、四角端點連線構成之矩形界定域」內（坐標檔 ~/共同任務A/fab_bounds.json）；域內候選不足 10 間時如實列出全部（591 ≤2,000萬池在該區域量體有限）。')
    L.append(f'> B 組分類（Ed 指定）：套房類（1房——含1房1廳、1房無廳、開放式）共 {len(studios)} 間；兩房以上類共 {len(bigs)} 間。編號 BS=套房、BC=兩房以上。')
    L.append('> 距離口徑（僅 B 組）：物件坐標＝內政部門牌資料庫（高雄市115.06版／台南市114.10版，共213萬筆）門牌級定位，無門牌級資料時退為巷弄/道路質心（標≈）；距廠＝至最近廠區中心直線。')
    L.append('> 每間「參考」標的下附：①2021 年後、同區同性質、距標的最近的 3 筆實價買賣 ②附近同性質出租供給量與最接近的 3 個出租案件租金比較。')
    L.append('> ⚠️ 口徑說明：591 開價單價以【使用坪】計，實價成交單價以【建物登記坪】計，系統性差約 1.2–1.4 倍。比率<1 屬【保守偏嚴】判斷——真實折價幅度比表面數字更大。出租案件皆為 591 在租盤使用坪口徑，互相可比。')
    L.append('')
    def table(rows, code, title, with_km):
        o = [f'## {title}', '']
        if not with_km:
            o.append('| # | 行政區 | 社區／地址 | 型態 | 格局 | 樓層 | 屋齡 | 總價(萬) | 坪數 | 開價單價(萬/坪) | 區中位實價 | 比率 | 連結 |')
            o.append('|---:|---|---|---|---|---|---|---:|---:|---:|---:|---:|---|')
        else:
            o.append('| # | 行政區 | 社區／地址 | 型態 | 格局 | 樓層 | 屋齡 | 總價(萬) | 坪數 | 開價單價(萬/坪) | 區中位實價 | 比率 | 距廠km | 連結 |')
            o.append('|---:|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|')
        if not rows:
            o.append('（本分類於界定域內暫無符合標的）')
            o.append('')
            return o
        for i, x in enumerate(rows, 1):
            cells = [f'{code}{i:02d}', x['district'],
                     f"{esc((x.get('community') or x['name'])[:14])}／{esc(x.get('addr','')[:20])}",
                     x['typ'], esc(x.get('lay', '—')), esc(x.get('floor', '—')), esc(x.get('age', '—')),
                     f"{x['price']:,.0f}", fmt_ping(x['ping']), f"{x['unit']:.2f}", str(x['med']),
                     f"**{x['ratio']:.2f}**"]
            if with_km:
                knm = x.get('km_note', '')
                cells.append(f"{x.get('km', '—')}（{x.get('km_at', '')}{('・' + knm) if knm else ''}）")
            cells.append(f"[591]({x['url']})")
            o.append('| ' + ' | '.join(cells) + ' |')
        o.append('')
        return o
    L += table(prof, 'A', 'A 組・最有獲利空間 標的一覽', False)
    L += table(studios, 'BS', 'B 組・套房類（1房・±3km 界定域內）標的一覽', True)
    L += table(bigs, 'BC', 'B 組・兩房以上類（±3km 界定域內）標的一覽', True)
    L.append('---')
    L.append('')
    L.append('## 每間參考標的之實價／出租對照')
    L.append('')
    raw = RAW[city]
    raw_near = raw['tsmc10']
    raw_studios = [t for t in raw_near if is_studio(t)]
    raw_bigs = [t for t in raw_near if not is_studio(t)]
    for grp, cn, items in (('profit30', 'A', raw['profit30']),
                           ('tsmcS', 'BS', raw_studios),
                           ('tsmcC', 'BC', raw_bigs)):
        if cn in ('BS', 'BC') and not items:
            L.append(f'（B 組・{"套房類" if cn == "BS" else "兩房以上類"}：界定域內暫無標的，無對照資料）')
            L.append('')
        for i, t in enumerate(items, 1):
            code = f'{cn}{i:02d}'
            head = f"### {code}　{t['city']}{t['district']}｜{esc((t.get('community') or t['name'])[:20])}"
            meta = f"{t['typ']}・{t['price']:,.0f}萬・{fmt_ping(t['ping'])}坪・開價{t['unit']:.1f}萬/坪・比率{t['ratio']:.2f}"
            if cn in ('BS', 'BC') and t.get('km') is not None:
                meta += f"・距{t.get('km_at', '廠')} {t['km']}km"
            L.append(head + f"（{meta}）")
            L.append('')
            L.append(f"地址：{esc(t.get('addr') or t.get('street'))}｜定位：{t.get('geo_src', '—')}｜[591連結]({t['url']})")
            L.append('')
            # ---- 實價買賣對照 ----
            cs = [c for c in t['sale_cands'] if c.get('price') and c.get('unit')]
            cs.sort(key=lambda c: c.get('date') or '', reverse=True)
            cs.sort(key=lambda c: c['km'] if c.get('km') is not None else 99)
            top = cs[:3]
            L.append('**附近實價登錄買賣（2021年後・同區同性質，按與標的距離排名）**')
            L.append('')
            if not top:
                L.append('（同區同性質 2021 年後無符合坪數的成交紀錄）')
                L.append('')
            else:
                L.append('| 排名 | 距離 | 地址 | 成交年月 | 坪數 | 總價(萬) | 成交單價(萬/坪) | vs開價 |')
                L.append('|---:|---|---|---|---:|---:|---:|---:|')
                for j, c in enumerate(top, 1):
                    diff = (c['unit'] / t['unit'] - 1) * 100 if c.get('unit') else None
                    L.append('| ' + ' | '.join([
                        str(j), fmt_km(c), esc(c['addr'][:26]), (c.get('date') or '—')[:7],
                        fmt_ping(c['ping']), f"{c['price'] / 10000:,.0f}", f"{c['unit']:.2f}",
                        (f'{diff:+.0f}%' if diff is not None else '—')]) + ' |')
                L.append('')
            # ---- 出租對照 ----
            sup = t['supply']
            rc = t['rent_cands']
            rc.sort(key=lambda c: (c['penalty'],
                                   c['km'] if c.get('km') is not None else 99,
                                   abs(c['ping'] - t['ping'])))
            seen = set()
            rtop = []
            for c in rc:
                if not (c.get('rent') and c.get('ping')): continue
                k = (c['road'], c['rent'], round(c['ping'], 1))
                if k in seen: continue
                seen.add(k); rtop.append(c)
                if len(rtop) == 3: break
            want = rc[0]['want'] if rc else '整層'
            L.append(f"**附近出租供給（591在租盤）**：全市 {sup['dist_total']} 件｜本區 {sup['dist']} 件｜同路段 {sup['same_road']} 件｜同房型（目標『{want}』）{sup['floor_class']} 件｜本區近12月實價租賃成交 {sup['rent_deals12']['dist']} 件（同路段 {sup['rent_deals12']['road']} 件）")
            L.append('')
            if not rtop:
                L.append('（591 在租盤中無同路段/近坪數可比較案件）')
                L.append('')
            else:
                L.append('| 案件 | 租金總額(元/月) | 坪數 | 每坪租金 | 型態 | 位置 | 距離 | 相似條件 |')
                L.append('|---:|---:|---:|---:|---|---|---|---|')
                for j, c in enumerate(rtop, 1):
                    sim = []
                    if c['same']: sim.append('同路段')
                    if not c['penalty']: sim.append('同房型')
                    L.append('| ' + ' | '.join([
                        str(j), f"{c['rent']:,}", fmt_ping(c['ping']),
                        f"{c['rent'] / c['ping']:,.0f}", f"{c['cls']}({esc(c['lay'])})",
                        esc(c['road']), fmt_km(c), '、'.join(sim) or '僅同區']) + ' |')
                mp = sum(c['rent'] / c['ping'] for c in rtop) / len(rtop)
                est = mp * t['ping']
                L.append('')
                L.append(f"- 同性質平均每坪租金 {mp:,.0f} 元 → 標的 {fmt_ping(t['ping'])} 坪約可收 **{est:,.0f} 元/月**（租金報酬率≈{est / t['price'] / 10000 * 12 * 100:.2f}%／年）")
                L.append('')
    lines_by_city[city] = L
    print(city, 'lines', len(L))
for city, L in lines_by_city.items():
    out = os.path.join(D('~/HousePurchase'), f'任務3A-{city}-{TODAY}.md')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', out, len('\n'.join(L)), 'chars')
