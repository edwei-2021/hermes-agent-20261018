# 任務3B 產報：四檔 txt（台積電近距/獲利空間 × 房屋/土地）。用法: python3 3b_report.py [日期]
import json, os, re, sys

B = os.path.expanduser('~/.hermes/cache/scratch/b3')
D = lambda p: os.path.expanduser(p)
TODAY = sys.argv[1] if len(sys.argv) > 1 else '2026-11-02'
ROWS = json.load(open(f'{B}/rows3b.json'))
EXTRA = json.load(open(f'{B}/extra3b.json'))
NEAR = json.load(open(f'{B}/near3b.json')) if os.path.exists(f'{B}/near3b.json') else {}
# Ed 11-03 規則：比率分母＝附近同類型(房屋≤2km／土地同段)近3年實價中位，禁行政區中位
for _t in ROWS:
    _n = NEAR.get(_t['url']) or {}
    _med = _n.get('med')
    _t['med_near'] = _med and round(_med * 10000)
    _t['near_n'] = _n.get('n'); _t['near_lv'] = _n.get('lv')
    _t['ratio'] = round(_t['unit'] / (_med * 10000), 2) if _med and _t.get('unit') else None
    _t['room'] = round((_med * 10000 - _t['unit']) / 10000 * _t['ping']) if _med and _t.get('unit') and _t.get('ping') else None
LVR_URL = 'https://lvr.land.moi.gov.tw/'

def glink(addr):
    # 案號無官方深連結（POST+token 站）；用門牌 Google 直連，第一筆即鏡像站該筆實價列
    from urllib.parse import quote
    addr = (addr or '').translate(str.maketrans('０１２３４５６７８９', '0123456789')).strip()
    return 'https://www.google.com/search?q=' + quote(f'"{addr}" 實價登錄')


FW = str.maketrans('０１２３４５６７８９', '0123456789')
EMOJI = re.compile(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]')
def esc(s):
    return (s or '—').translate(FW).strip()

def fmt_lay(s):
    s = esc(s)
    m = re.match(r'^(\d)(\d)[厅廳]?$', s)
    return f'{m.group(1)}房{m.group(2)}廳' if m else s

def block(code, t, with_fab):
    L = []
    L.append('-' * 44)
    L.append(f'【{code}】{t["district"].replace(t["city"],"")}｜{esc(t["addr"])}')
    L.append('-' * 44)
    L.append(f'  案號：{esc(t["case"])}｜{esc(t["round"])}｜開標 {esc(t["date"])}')
    row2 = f'  底價 {t["price"]:,.1f} 萬｜{t["ping"]:,.1f} 坪｜底價單價 {t["unit"]:,.0f} 元/坪'
    if t.get('med_near'):
        row2 += f'｜附近同型3年實價中位 {t["med_near"]:,.0f} 元/坪（{t.get("near_lv") or ""}・n={t.get("near_n")}）'
    else:
        row2 += '｜附近無足夠同類型實價參考（2km內／同段 <3 件）'
    L.append(row2)
    if t['ratio'] is not None:
        L.append(f'  折價比率 {t["ratio"]:.2f}｜理論空間 {t["room"]:,} 萬')
        if t['ratio'] < (0.25 if t['kind'] == '土地' else 0.15):
            L.append('  注意：折價比率異常偏低，可比中位與標的使用可能不一致（農保地／未保存建物／巷道縱深等），先查使用分區與公告現況（標的本身均為100%持有）')
    else:
        L.append('  （附近同型參考不足，未列比率）')
    if with_fab and t.get('fab_km') is not None:
        L.append(f'  距台積電{esc(t["fab"])}中心：{t["fab_km"]} km')
    if (t.get('geo_lv') or '').startswith('?'):
        L.append('  （定位備註：門牌來源檔疑似錯位且地圖無該巷道紀錄，距離僅供參考）')
    if t['kind'] == '土地' and t['zone'] != '—':
        L.append(f'  使用分區：{esc(t["zone"])}')
    L.append(f'  點交：{esc(t["dj"])}｜權利範圍：{esc(t["rr"])}')
    if t['bad'] and t['bad'] != '—':
        L.append(f'  清單條件：{esc(t["bad"])}')
    why = EMOJI.sub('', esc(t['why']))
    if why and why != '—':
        L.append(f'  現況重點：{why[:88]}')
    L += extra_block(t)
    L.append(f'  來源（公告・現況・市價比較）：{t["url"]}')
    L.append('')
    return L

def fkm(c):
    return f'{c["km"]:.2f} km' if c.get('km') is not None else '同區'

def extra_block(t):
    ex = EXTRA.get(t['url']) or {}
    L = ['']
    unit_w = t['unit'] / 10000  # 底價單價 元/坪 → 萬/坪
    if t['kind'] == '房屋':
        tty = ex.get('typ') or '未知'
        src = ex.get('typ_src') or ''
        if tty == '未知':
            L.append('  建物形態：未確認（比對未限定型態，比對結果請自行核對建物型態）')
        else:
            L.append(f'  建物形態：{tty}（判定來源：{src}）')
        nr = NEAR.get(t['url']) or {}
        cs = nr.get('top3') or []
        lvtxt = nr.get('lv') or ''
        L.append(f'  〔附近實價登錄買賣〕（2km 內同建物形態・近3年・最近距離排序；比對基準：{lvtxt}）')
        if not cs:
            L.append('    （2km 內無同類型成交紀錄）')
        for j, c in enumerate(cs[:3], 1):
            diff = (c['unit'] / unit_w - 1) * 100 if unit_w else None
            y = str(c['ymd']); y = f'{y[:3]}-{y[3:5]}' if len(y) >= 6 else '—'
            line = (f'    {j}. {c["dist_m"]:,} m｜{y}｜{esc(c["addr"][:30])}｜'
                    f'{c["ping"]:,.1f} 坪｜{c["unit"] * c["ping"]:,.0f} 萬（{c["unit"]:.1f} 萬/坪')
            if diff is not None:
                line += f'，vs 底價 {diff:+.0f}%'
            line += f'）｜{esc(c.get("bt") or "—")}'
            L.append(line)
            if c.get('id'):
                L.append(f'       實登編號 {c["id"]}｜查證：{glink(c["addr"])}')
        L.append('')
        rc = ex.get('rent_cands') or []
        sup = ex.get('supply') or {}
        L.append('  〔附近出租案件〕')
        if sup:
            rd = sup.get('rent_deals12', {})
            L.append(f"    供給量：全市 {sup.get('city_total', 0):,} 件｜本區 {sup.get('dist', 0):,} 件｜"
                     f"同路段 {sup.get('same_road', 0):,} 件｜同房型 {sup.get('floor_class', 0):,} 件｜"
                     f"本區近12月租賃成交 {rd.get('dist', 0):,} 件（同路段 {rd.get('road', 0)} 件）")
        if not rc:
            L.append('    （附近無出租案件）')
        else:
            for j, c in enumerate(rc[:3], 1):
                sim = []
                if c['same']: sim.append('同路段')
                if not c['penalty']: sim.append('同房型')
                bad = []
                if c['penalty']: bad.append('房型不同')
                if c.get('det'): bad.append('非透天描述')
                nm2 = ''
                m = re.search(r'([^|-]+)-(?:大樓|華廈|公寓|透天)', c.get('txt') or '')
                if m: nm2 = esc(m.group(1).strip())[-12:] + '｜'
                L.append(f"    {j}. {fkm(c)}｜{nm2}{c['cls']}・{esc(c['lay'])}｜{c['ping']:,.1f} 坪｜"
                         f"{c['rent']:,} 元/月（{c['rent'] / c['ping']:,.0f} 元/坪）｜"
                         f"{('、'.join(sim) if sim else '僅同區') + ('，' + '、'.join(bad) if bad else '')}")
                L.append(f"       https://rent.591.com.tw/rent-detail-{c['cid']}.html")
            mp = sum(c['rent'] / c['ping'] for c in rc[:3]) / len(rc[:3])
            est = mp * (t['ping'] or 0)
            y = f'（租金報酬率≈{est / (t["price"] * 10000) * 12 * 100:.2f}%／年，以底價計）' if t['price'] else ''
            L.append(f'    ▸ 同性質平均每坪租金 {mp:,.0f} 元 → 標的 {t["ping"]:,.1f} 坪約可收 {est:,.0f} 元/月{y}')
            if '持分' in (t.get('rr') or ''):
                L.append('    注意：本件權利範圍為持分，出租收益须按持分比例與共有人協議，非整棟收租')
    else:
        nr = NEAR.get(t['url']) or {}
        cs = nr.get('top3') or []
        L.append(f'  〔附近實價登錄買賣〕（同段同類・近3年・最近成交；比對基準：{nr.get("lv") or "同段"}）')
        if not cs:
            L.append('    （同段近3年無同類型成交紀錄）')
        for j, c in enumerate(cs[:3], 1):
            diff = (c['unit'] / unit_w - 1) * 100 if unit_w else None
            y = str(c['ymd']); y = f'{y[:3]}-{y[3:5]}' if len(y) >= 6 else '—'
            line = (f'    {j}. {y}｜{esc(c["addr"][:32])}｜{c["ping"]:,.1f} 坪｜'
                    f'{c["unit"] * c["ping"]:,.0f} 萬（{c["unit"]:.2f} 萬/坪')
            if diff is not None:
                line += f'，vs 底價 {diff:+.0f}%'
            line += '）'
            L.append(line)
            if c.get('id'):
                L.append(f'       實登編號 {c["id"]}｜查證：{glink(c["addr"])}')
        L.append('    土地無住宅出租比較，不列出租案件')
    L.append('')
    return L

def render(kind, title, items, with_fab, codes, notes, out, foot=None):
    L = [f'任務3B 台南×高雄・{kind}・{title}（{len(items)} 間｜{TODAY}）', '=' * 44, '']
    for n in notes:
        L.append(n)
    L.append('')
    for city in ('台南市', '高雄市'):
        sub = [t for t in items if t['city'] == city]
        L.append(f'【{city}・共 {len(sub)} 間】')
        if not sub:
            L.append('  （無符合標的）'); L.append(''); continue
        for i, t in enumerate(sub, 1):
            L.append(f'  {codes[0]}{i:02d}｜{t["district"].replace(city,"")}｜{esc(t["addr"])[:24]}｜'
                     f'{t["price"]:,.0f} 萬・{t["ping"]:,.0f} 坪'
                     + (f'・比率 {t["ratio"]:.2f}' if t['ratio'] is not None else '')
                     + (f'・距{esc((t.get("fab") or "").split("（")[0])}中心 {t["fab_km"]}km' if with_fab and t.get('fab_km') is not None else ''))
        L.append('')
    if foot:
        L.append('※ ' + foot); L.append('')
    i = 0
    for city in ('台南市', '高雄市'):
        for t in [x for x in items if x['city'] == city]:
            i += 1
            L += block(f'{codes[0]}{i:02d}', t, with_fab)
    os.makedirs(D('~/HousePurchase'), exist_ok=True)
    p = D(f'~/HousePurchase/{out}')
    open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('WROTE', p)

HDR_COMMON = ['比較基準（Ed 11-03 修訂）：附近同類型近3年實價登錄中位單價——房屋＝半徑2公里內同建物形態成交（不足時依序放寬：電梯同族2km→同型3km→2-3km不限型並註記），土地＝同段同使用類別成交；折價比率＝底價單價÷該附近同型中位，越低越便宜；附近同型成交 <3 件者不列比率、不進排行。行政區中位數已停用。',
              '理論空間＝（實價中位−底價單價）×坪數，為全權、點交、無瑕疵情境的上限，未扣稅費・清場・修繕。',
              '法院公告可能落後約2週，開標日前務必至 aomp109.judicial.gov.tw 以案號核對最新狀態。']

near = [t for t in ROWS if t['inr']]
near.sort(key=lambda t: (t['kind'] != '房屋', t['city'], t['ratio'] if t['ratio'] is not None else 9))
render('法拍房屋', '台積電近距', [t for t in near if t['kind'] == '房屋'], True, ['B'],
       HDR_COMMON + ['台積電近距定義（Ed 11-03 修訂）：以廠區中心座標為圓心、半徑3公里的圓形範圍，圓內始列入；圓外或無法定位者不列；所列距離為物件實際門牌坐標至廠區中心直線。'],
       f'任務3B-台南×高雄-法拍房屋-台積電近距-{TODAY}.txt')
render('法拍土地', '台積電周邊', [t for t in near if t['kind'] == '土地'], False, ['BL'],
       HDR_COMMON + ['土地為地號地址、無法精確定位，故不標距離；本檔以緊鄰台南科學園區廠區的行政區（台南：善化・安定・新市・歸仁／高雄：楠梓・橋頭）篩選。'],
       f'任務3B-台南×高雄-法拍土地-台積電周邊-{TODAY}.txt')

used = {id(t) for t in near}
for kind, fn, code, floor, wnote in (('法拍房屋', '房屋', 'A', 0.15, '多為持分或未保存登記建物，先查權利範圍再看折價'),
                                     ('法拍土地', '土地', 'AL', 0.25, '多為使用分區待查之農保地，同段同類可比性仍受分區影響')):
    items = []
    stats = {}
    for city in ('台南市', '高雄市'):
        sub = [t for t in ROWS if t['kind'] == fn and t['city'] == city and id(t) not in used]
        pool = sorted([t for t in sub if t.get('med_near') and t['ratio'] is not None and t['ratio'] >= floor],
                      key=lambda t: t['ratio'])
        items += pool[:10 if fn == '土地' else 15]  # 土地另列10筆（Ed 11-03 確認③）
        nodata = sum(1 for t in sub if not t.get('med_near'))
        weird = sum(1 for t in sub if t.get('med_near') and t['ratio'] is not None and t['ratio'] < floor)
        stats[city] = (nodata, weird)
    foot = '；'.join(f'{c}另有 {n} 件附近同型參考不足（2km內／同段 <3 件）、{w} 件折價比率低於門檻已排除（{wnote}）'
                     for c, (n, w) in stats.items())
    render(kind, '最有獲利空間', items, False, [code], HDR_COMMON,
           f'任務3B-台南×高雄-{kind}-獲利空間-{TODAY}.txt', foot=foot)
