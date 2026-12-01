# 任務5A-3：公寓1-3樓(≥20坪) 或 電梯大樓(公設比≤20%)・每坪≤110萬 完整PDF
import json, os, re, sys
import importlib.util as ilu

SD = os.path.expanduser('~/Task5/scripts/t5a')
D = os.path.expanduser('~/Task5/data/t5a')
src = open(SD + '/t5a_pdf1113.py', encoding='utf-8').read()
marker = "story = [Paragraph("
sys.path.insert(0, SD)
os.chdir(D)
ns = {'__name__': '__t5a3_base__'}
exec(compile(src[:src.index(marker)], 't5a_pdf1113_base', 'exec'), ns)

Paragraph = ns['Paragraph']; Spacer = ns['Spacer']; HRFlowable = ns['HRFlowable']
KeepTogether = ns['KeepTogether']; HexColor = ns['HexColor']
st_title = ns['st_title']; st_sub = ns['st_sub']; st_note = ns['st_note']
st_chap = ns['st_chap']; st_item = ns['st_item']; st_body = ns['st_body']; st_ex = ns['st_ex']
esc = ns['esc']; item_block = ns['item_block']; low_floor = ns['low_floor']
marks_of = ns['marks_of']; unit_yuan = ns['unit_yuan']
MAIN = ns['MAIN']; SE4 = ns['SE4']

def uy(x):
    u = x.get('unit') or 0
    return u * 10000 if u and u < 30000 else u

import csv as _csv, math as _math
MRT = []
for r in _csv.DictReader(open(os.path.expanduser('~/CommonTasks/mrt/mrt_stations.csv'), encoding='utf-8')):
    try:
        MRT.append((r['name'], float(r['latitude']), float(r['longitude'])))
    except Exception:
        pass
assert len(MRT) >= 100, f'MRT 站檔異常只有 {len(MRT)} 站'

def nearest_mrt(x):
    ll = x.get('latlng')
    if not ll or len(ll) != 2:
        return None
    la, lo = ll
    best, bd = None, 1e18
    for nm, sla, slo in MRT:
        dx = (lo - slo) * _math.cos(_math.radians(la)) * 111320
        dy = (la - sla) * 110540
        d = dx * dx + dy * dy
        if d < bd:
            bd, best = d, nm
    return best, int(round(_math.sqrt(bd)))

pub = {}
gone_ids, nospec_ids = [], []
for ln in open(D + '/pubfac_dom.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    k = str(r['id'])
    if r.get('pub') is not None:
        pub[k] = r
    elif r.get('gone'):
        gone_ids.append(k)
    elif r.get('nospec'):
        nospec_ids.append(k)
nospec_ids = [k for k in set(nospec_ids) if k not in pub]
gone_ids = [k for k in set(gone_ids) if k not in pub]

A = [x for x in MAIN if low_floor(x.get('floor')) in (1, 2, 3)
     and (x.get('qz') or 0) >= 20 and 0 < uy(x) <= 1_100_000]
B = []
b_nospec, b_gone, b_over = [], [], []
for x in SE4:
    if not (0 < uy(x) <= 1_100_000):
        continue
    k = str(x['id'])
    if k in pub:
        qz = x.get('qz') or 0
        ratio = pub[k]['pub'] / qz if qz else None
        if ratio is not None and ratio <= 0.201:
            x2 = dict(x); x2['pub'] = pub[k]['pub']; x2['ratio'] = round(ratio * 100, 1)
            B.append(x2)
        else:
            b_over.append((x, round((ratio or 0) * 100, 1)))
    elif k in gone_ids:
        b_gone.append(x)
    else:
        b_nospec.append(x)
A.sort(key=lambda x: x['unit'])
B.sort(key=lambda x: x['unit'])
today = ns['today']
print('A', len(A), 'B', len(B), 'over', len(b_over), 'nospec', len(b_nospec), 'gone', len(b_gone))

titles = {}
for fn in ('台北市.jsonl', '台北市_v2.jsonl', '台北市_1113.jsonl'):
    if not os.path.exists(D + '/' + fn):
        continue
    for ln in open(D + '/' + fn, encoding='utf-8'):
        r = json.loads(ln)
        if r.get('houseid') and r.get('title'):
            titles[str(r['houseid'])] = str(r['title']).strip()

def T(x):
    return titles.get(str(x['id'])) or str(x.get('title') or '')

def block(x, tag):
    para = []
    head = (f"{x['id']}{marks_of(x)}｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜"
            + (f"每坪土地 {x['td_unit']:,} 元（持有土地 {x['td']} 坪）" if x.get('td') else '每坪土地 —（未列持分）')
            + f"｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}")
    para.append(Paragraph(head, st_item))
    zone = '＋'.join(z.replace('第', '').replace('區域', '') for z in x.get('zones') or [''])
    age = esc(str(x.get('age') or '')).replace('屋齡', '')
    para.append(Paragraph(f"掛牌主題：{esc(T(x))}", st_body))
    extra = ''
    if x.get('ratio') is not None:
        extra = f"｜共用部分 {x.get('pub')} 坪・公設比約 {x['ratio']}%（掛牌頁登記值÷權狀）"
    para.append(Paragraph(f"{tag}｜樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {age}｜區域：第{zone}區域"
                          + (f"｜建築形態 {esc(str(x.get('shape') or x.get('purpose') or ''))}" if x.get('shape') or x.get('purpose') else '')
                          + extra, st_body))
    nr = nearest_mrt(x)
    para.append(Paragraph(('最近捷運站：' + esc(nr[0]) + f"｜直線距離約 {nr[1]:,} 公尺") if nr else '最近捷運站：（無座標，無法計算）', st_body))
    tail = item_block(x, with_cases=True, show_head=False)
    para += getattr(tail, '_content', None) or [tail]
    return KeepTogether(para)

story = [Paragraph(f'任務5A-3｜公寓 1-3 樓（≥20 坪）{len(A)} 件＋電梯建築（公設比≤20%）{len(B)} 件｜每坪均價 ≤110 萬', st_title),
         Paragraph(f'日期 {today}｜依任務5A 作法完整資訊：每件附附近 2 公里相似實價登錄 3 筆＋內政部實登租賃參考＋都更五軌查核＋591 掛牌連結｜基線＝任務5A 11-13 全量重掃版（三園區 3 公里、總價 3,000 萬內）', st_sub), Spacer(1, 6)]
notes = [
    '【選取條件（Ed 11-13 指示）】① 無電梯公寓：現況樓層 1、2、3 樓且權狀 ≥20 坪；② 電梯建築（電梯大樓/華廈/電梯公寓）：公設比 ≤20%；③ 兩者每坪均價（總價÷權狀坪）皆 ≤110 萬。基線＝任務5A 正式版清單，5A 已排除者（<18 坪公寓、1 房、法拍程序件、假 pin）不在範圍。',
    '【公設比口徑】＝591 掛牌頁「物件規格」登記之「共用部分」坪數 ÷ 權狀坪數（不含車位之案件以掛牌標示為準）。掛牌頁未登規格者無法證明 ≤20%，一律不列入第二章，於附錄乙逐件註明；數據取得日 2026-11-13。',
    '【排序】各章依每坪價格低到高。編號為 591 完整掛牌代碼；【N樓・低樓層】【新增】沿用任務5A 11-13 標示制。',
    '【捷運距離】最近捷運站以物件實際座標（591 掛牌頁定位）對臺北捷運 113 站（臺北市資料大平臺 11-09 圖資、OSM 交叉驗證）取直線距離最近者；為直線距離，非步行路線距離。',
    f'【每坪 110 萬上緣】第一章另有 5 件 109.8~109.9 萬/坪 貼線列入；超過 110 萬者一律不入（含原任務5A 清單中 110.1 萬以上之低樓層公寓）。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

story.append(Paragraph(f'第一章｜無電梯公寓・1-3 樓・權狀 ≥20 坪・每坪 ≤110 萬（{len(A)} 件）', st_chap))
for x in A:
    story.append(block(x, f"公寓・{low_floor(x.get('floor'))}樓"))
story.append(Paragraph(f'第二章｜電梯建築・公設比 ≤20%・每坪 ≤110 萬（{len(B)} 件）', st_chap))
for x in B:
    story.append(block(x, '電梯・' + str(x.get('shape') or x.get('purpose') or '')))

story.append(Paragraph(f'附錄甲｜電梯建築每坪≤110萬但公設比 >20%（{len(b_over)} 件，僅列編號與公設比）', st_chap))
for x, rt in sorted(b_over, key=lambda z: -z[1])[:400]:
    story.append(Paragraph(f"{x['id']}｜公設比約 {rt}%｜{esc(x['addr'])}｜{x['qz']} 坪｜{x['price']} 萬", st_ex))
story.append(Paragraph(f'附錄乙｜掛牌頁未登共用部分規格，無法證明公設比 ≤20%（{len(b_nospec)} 件）', st_chap))
for x in sorted(b_nospec, key=lambda z: str(z['id'])):
    story.append(Paragraph(f"{x['id']}｜{esc(x['addr'])}｜{x['qz']} 坪｜{x['price']} 萬｜掛牌頁未登主建物/共用部分", st_ex))
story.append(Paragraph(f'附錄丙｜本次覆核已下架（{len(b_gone)} 件，號碼作廢）', st_chap))
for x in b_gone:
    story.append(Paragraph(f"{x['id']}｜{esc(x['addr'])}｜11-13 掛牌頁覆核已下架", st_ex))

out = os.path.expanduser(f'~/HousePurchase/任務5A-3-低樓層公寓與低公設電梯-{today}.pdf')
doc = ns['SimpleDocTemplate'](out, pagesize=ns['A4'], leftMargin=1.4 * ns['cm'], rightMargin=1.2 * ns['cm'], topMargin=1.2 * ns['cm'], bottomMargin=1.2 * ns['cm'])
doc.build(story)

def maprow(x, grp):
    nr = nearest_mrt(x) or ('—', None)
    return {'id': str(x['id']), 'grp': grp, 't': T(x), 'addr': f"{x.get('district','')} {x.get('addr','')}",
            'price': x.get('price'), 'unit': round(unit_yuan(x['unit'])) if x.get('unit') else None,
            'qz': x.get('qz'), 'floor': str(x.get('floor') or ''), 'age': str(x.get('age') or ''),
            'ratio': x.get('ratio'), 'pub': x.get('pub'), 'mrt': nr[0], 'mrt_m': nr[1],
            'lat': x['latlng'][0], 'lng': x['latlng'][1], 'url': x.get('url') or f"https://sale.591.com.tw/home/house/detail/2/{x['id']}.html"}
rowsm = [maprow(x, 'A') for x in A] + [maprow(x, 'B') for x in B]
json.dump(rowsm, open(D + '/map5a3.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('MAP_ROWS', len(rowsm))
print('PDF_DONE', out, os.path.getsize(out), 'bytes | A', len(A), '| B', len(B), '| 附錄甲', len(b_over), '乙', len(b_nospec), '丙', len(b_gone))
