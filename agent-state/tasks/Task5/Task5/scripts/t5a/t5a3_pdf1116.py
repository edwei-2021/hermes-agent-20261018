# 任務5A-3（11-16 修訂版）：公寓1-3樓(≥20坪) 或 電梯建築(共用比≤20%)・每坪≤115萬
# 新增：11-16 上架狀態覆核（下架→另掛搜尋＋實登成交線索標註）；租金＝目前招租分租套房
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
st_rent = ns.get('st_rent'); st_rh = ns.get('st_rh')
esc = ns['esc']; item_block = ns['item_block']; low_floor = ns['low_floor']
marks_of = ns['marks_of']; unit_yuan = ns['unit_yuan']
MAIN = ns['MAIN']; SE4 = ns['SE4']
TH = 1_150_000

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

STATUS = json.load(open(D + '/t5a3_status1116.json')) if os.path.exists(D + '/t5a3_status1116.json') else {}
GOV = json.load(open(D + '/t5a3_gonedetail1116.json')) if os.path.exists(D + '/t5a3_gonedetail1116.json') else {}

A = [x for x in MAIN if low_floor(x.get('floor')) in (1, 2, 3)
     and (x.get('qz') or 0) >= 20 and 0 < uy(x) <= TH]
B = []
b_nospec, b_gone, b_over = [], [], []
for x in SE4:
    if not (0 < uy(x) <= TH):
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
    elif k in gone_ids or STATUS.get(k) == 'dead':
        b_gone.append(x)
    else:
        if (x.get('qz') or 0) > 19:
            x2 = dict(x); x2['ns'] = True
            B.append(x2)
        else:
            b_nospec.append(x)
A.sort(key=lambda x: x['unit'])
B.sort(key=lambda x: x['unit'])
today = ns['today']
print('A', len(A), 'B', len(B), 'over', len(b_over), 'nospec', len(b_nospec), 'gone', len(b_gone))

def st_note_line(x):
    k = str(x['id'])
    if k in gone_ids or STATUS.get(k) == 'dead':
        g = GOV.get(k) or {}
        rl = g.get('relist') or []
        dl = g.get('deals') or []
        rlc = [r for r in rl if r.get('confirmed')]
        rlr = [r for r in rl if not r.get('confirmed')]
        t = '【11-16 狀態・已下架】'
        if rlc:
            t += '591 覆核尋得同路段疑似同一標的另掛在售（頁面驗證仍上架）：' + '；'.join(
                f"新掛牌 id {r['id']}「{esc(r.get('title') or '')[:34]}」 {r['url']}" for r in rlc[:2]) + '。請以新號碼追蹤。'
        elif dl:
            lv = '同巷弄' if (dl[0].get('lvl') == 'lane') else '同路段（無同巷命中，線索較寬鬆）'
            t += f'未見同一標的另行刊登之確證；115 年實價登錄{lv}出現同面積（±25%）成交線索：' + '；'.join(
                f"{d['ym']} {d['addr']} {d['tp_wan']:,} 萬（約 {d['ping']} 坪）" for d in dl[:3]) + '——疑似已成交，請以門牌人工確認。'
            if rlr:
                t += '（另有同路段其他案件 id ' + '、'.join(r['id'] for r in rlr[:2]) + '，不足以判定為同一標的。）'
        else:
            t += '已另無相同目標物刊登（591 路段關鍵字搜尋無案件級命中），115 年實登亦無同巷弄/路段同面積成交線索；可能已成交未登錄、改掛他平台或不再出售。'
            if rlr:
                t += '（同路段其他案件 id ' + '、'.join(r['id'] for r in rlr[:2]) + '，地址巷弄不符。）'
        return t
    if STATUS.get(k) == 'unknown':
        return '【11-16 狀態・查核不明】591 頁面無回應，上架狀態未確認。'
    return None

titles = {}
for fn in ('台北市.jsonl', '台北市_v2.jsonl', '台北市_1113.jsonl', '台北市_1116.jsonl'):
    if not os.path.exists(D + '/' + fn):
        continue
    for ln in open(D + '/' + fn, encoding='utf-8'):
        r = json.loads(ln)
        if r.get('houseid') and r.get('title'):
            titles[str(r['houseid'])] = str(r['title']).strip()

def T(x):
    return titles.get(str(x['id'])) or str(x.get('title') or '')

NEWJ = json.load(open(D + '/t5a3_new1116.json')) if os.path.exists(D + '/t5a3_new1116.json') else {'A': [], 'B': []}
NEW_A = set(map(str, NEWJ['A']))
NEW_B = set(map(str, NEWJ['B']))
NSset = {str(x['id']) for x in B if x.get('ns')}
NEW_B |= NSset
NEWset = NEW_A | NEW_B

def new_reason(x):
    if str(x['id']) in NSset:
        return '新規則：未登共用部分規格・>19坪列入'
    uv = round(unit_yuan(x['unit'])) if x.get('unit') else 0
    return '因 110→115 價格帶放寬' if uv > 1_100_000 else '新掛牌／新入選'

def block(x, tag):
    para = []
    k = str(x['id'])
    goneflag = (k in gone_ids) or STATUS.get(k) == 'dead'
    head = (('[已下架] ' if goneflag else '') +
            ('' if k in NEWset else '') +
            f"{x['id']}{marks_of(x)}{'　<font color=\"#8a6d00\"><b>【本輪新增・' + new_reason(x) + '】</b></font>' if k in NEWset else ''}{'　<font color=\"#6a1b9a\">【未登共用部分規格】</font>' if x.get('ns') else ''}｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜"
            + (f"每坪土地 {x['td_unit']:,} 元（持有土地 {x['td']} 坪）" if x.get('td') else '每坪土地 —（未列持分）')
            + f"｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}")
    para.append(Paragraph(head, st_item))
    snline = st_note_line(x)
    if snline:
        para.append(Paragraph(esc(snline), st_note))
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

nA_dead = sum(1 for x in A if str(x['id']) in gone_ids or STATUS.get(str(x['id'])) == 'dead')
nB_dead = sum(1 for x in B if str(x['id']) in gone_ids or STATUS.get(str(x['id'])) == 'dead')
story = [Paragraph(f'任務5A-3（11-16 修訂版）｜公寓 1-3 樓（≥20 坪）{len(A)} 件＋電梯建築（共用比≤20% 或未登規格＞19 坪）{len(B)} 件｜每坪均價 ≤115 萬', st_title),
         Paragraph(f'日期 {today}｜依任務5A 作法完整資訊：每件附附近 2 公里相似實價登錄 3 筆＋目前招租【分租套房】租金參考＋都更五軌查核＋591 掛牌連結｜基線＝任務5A 11-16 全量重掃版（三園區 3 公里、總價 3,000 萬內）', st_sub), Spacer(1, 6)]
notes = [
    '【選取條件（Ed 11-16 指示微調）】① 第一章・無電梯公寓：現況樓層 1、2、3 樓且權狀 ≥20 坪、每坪均價 ≤115 萬；② 第二章・電梯建築（電梯大樓/華廈/電梯公寓）：共用部分÷權狀 ≤20%、每坪均價 ≤115 萬（11-13 版的 110 萬上緣依指示放寬至 115 萬）；掛牌頁未登共用部分規格、但權狀＞19 坪者依 Ed 11-16 指示列入並標註【未登共用部分規格】。基線＝任務5A 11-16 正式版清單，5A 已排除者（<18 坪公寓、1 房、法拍程序件、假 pin）不在範圍。',
    '【上架狀態標註（Ed 11-16 指示新增）】11-16 以雙通道（m.591 重導向＋桌面頁）逐件覆核上架狀態；已下架者在條目內以【11-16 狀態・已下架】標註，並做兩線追查：(a) 591 售屋路段關鍵字搜尋——是否同一標的另外刊登（案件級命中：同主幹道含段＋巷/弄一致）；(b) 115 年第 1~3 季實價登錄——同巷弄、面積 ±25% 的成交線索（僅供疑似提示，成交與否需門牌級人工確認）。三態：已下架・疑似另掛／已下架・疑似成交／已下架・無另掛無成交線索。',
    '【租金口徑（Ed 11-16 指示改版）】租金參考＝591租屋網「目前刊登中」之分租套房（物件 pin 直線 3km 內最近 3 筆，不足依序以獨立套房／雅房補列並標註類別）＋800m 內分租套房刊登月租中位；數據取得日 2026-11-16。',
    '【公設比口徑】＝591 掛牌頁「物件規格」登記之「共用部分」坪數 ÷ 權狀坪數。掛牌頁未登規格者依 Ed 11-16 指示：權狀 ＞19 坪者列入第二章並標註【未登共用部分規格】（共用比無法保證 ≤20%）；≤19 坪者列附錄乙；舊數據取自 11-13、新增件取自 11-16。',
    '【排序】各章依每坪價格低到高。編號為 591 完整掛牌代碼；【N樓・低樓層】【新增】沿用任務5A 標示制。',
    '【捷運距離】最近捷運站以物件實際座標（591 掛牌頁定位）對臺北捷運 113 站取直線距離最近者；為直線距離，非步行路線距離。',
    f'【覆核統計】第一章下架 {nA_dead} 件／第二章下架 {nB_dead} 件（章內保留原排名並標註狀態，不刪條目）；另有電梯候選於本輪下架 {len(b_gone)} 件列附錄丙。',
    f'【本輪新增（Ed 11-16 指示標註）】以 11-13 版報告正文為基準逐件比對：本輪新增第一章 {len(NEW_A & {str(x["id"]) for x in A})} 件、第二章 {len(NEW_B & {str(x["id"]) for x in B})} 件（金色【本輪新增】標註）；其中因價格帶由 110 放寬至 115 萬而入選 {sum(1 for x in A + B if str(x["id"]) in NEWset and (round(unit_yuan(x["unit"])) if x.get("unit") else 0) > 1_100_000)} 件、其餘為新掛牌或新入選。明細見附錄丁。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=HexColor('#999999')))

story.append(Paragraph(f'第一章｜無電梯公寓・1-3 樓・權狀 ≥20 坪・每坪 ≤115 萬（{len(A)} 件）', st_chap))
for x in A:
    story.append(block(x, f"公寓・{low_floor(x.get('floor'))}樓"))
story.append(Paragraph(f'第二章｜電梯建築・共用比 ≤20%（或未登共用部分規格・權狀＞19 坪）・每坪 ≤115 萬（{len(B)} 件，其中未登規格 {len(NSset)} 件）', st_chap))
for x in B:
    story.append(block(x, '電梯・' + str(x.get('shape') or x.get('purpose') or '')))

story.append(Paragraph(f'附錄甲｜電梯建築每坪≤115萬但共用比 >20%（{len(b_over)} 件，僅列編號與共用比）', st_chap))
for x, rt in sorted(b_over, key=lambda z: -z[1])[:400]:
    story.append(Paragraph(f"{x['id']}｜共用比約 {rt}%｜{esc(x['addr'])}｜{x['qz']} 坪｜{x['price']} 萬", st_ex))
story.append(Paragraph(f'附錄乙｜掛牌頁未登共用部分規格、且權狀 ≤19 坪（未列入第二章，{len(b_nospec)} 件）', st_chap))
for x in sorted(b_nospec, key=lambda z: str(z['id'])):
    story.append(Paragraph(f"{x['id']}｜{esc(x['addr'])}｜{x['qz']} 坪｜{x['price']} 萬｜掛牌頁未登主建物/共用部分", st_ex))
story.append(Paragraph(f'附錄丙｜電梯候選・本次覆核已下架（{len(b_gone)} 件；有另掛/成交線索者附註）', st_chap))
for x in sorted(b_gone, key=lambda z: str(z['id'])):
    k = str(x['id']); g = GOV.get(k) or {}
    rl = g.get('relist') or []; dl = g.get('deals') or []
    tail = ''
    if rl:
        tail = '；疑似另掛 ' + '、'.join(f"id {r['id']}" for r in rl[:2])
    elif dl:
        tail = '；疑似成交（實登 ' + '；'.join(f"{d['ym']} {d['tp_wan']:,}萬" for d in dl[:2]) + '）'
    story.append(Paragraph(f"{x['id']}｜{esc(x['addr'])}｜{x['qz']} 坪｜11-16 覆核已下架{esc(tail)}", st_ex))

story.append(Paragraph(f'附錄丁｜本輪新增一覽（對比 11-13 版正文；共 {len(NEWset)} 件）', st_chap))
for label, lst, newset in (('第一章・公寓', A, NEW_A), ('第二章・電梯', B, NEW_B)):
    sub = [x for x in lst if str(x['id']) in newset]
    story.append(Paragraph(f'◆ {label}（{len(sub)} 件）', st_item))
    for x in sorted(sub, key=lambda z: unit_yuan(z['unit']) or 0):
        gflag = (str(x['id']) in gone_ids) or STATUS.get(str(x['id'])) == 'dead'
        story.append(Paragraph(f"{x['id']}｜{esc(x['addr'])}｜{x['qz']} 坪｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜{new_reason(x)}" + ('｜⚠11-16 已下架' if gflag else ''), st_ex))

out = os.path.expanduser(f'~/HousePurchase/任務5A-3-低樓層公寓與低共用比電梯-115萬-{today}.pdf')
doc = ns['SimpleDocTemplate'](out, pagesize=ns['A4'], leftMargin=1.4 * ns['cm'], rightMargin=1.2 * ns['cm'], topMargin=1.2 * ns['cm'], bottomMargin=1.2 * ns['cm'])
doc.build(story)

def maprow(x, grp):
    nr = nearest_mrt(x) or ('—', None)
    k = str(x['id'])
    goneflag = (k in gone_ids) or STATUS.get(k) == 'dead'
    g = GOV.get(k) or {}
    ttl = T(x) + ('（11-16已下架・疑似另掛）' if goneflag and (g.get('relist') or []) else
                  ('（11-16已下架・疑似成交）' if goneflag and (g.get('deals') or []) else
                   ('（11-16已下架）' if goneflag else '')))
    return {'id': k, 'grp': grp, 't': ttl, 'addr': f"{x.get('district','')} {x.get('addr','')}",
            'price': x.get('price'), 'unit': round(unit_yuan(x['unit'])) if x.get('unit') else None,
            'qz': x.get('qz'), 'floor': str(x.get('floor') or ''), 'age': str(x.get('age') or ''),
            'ratio': x.get('ratio'), 'pub': x.get('pub'), 'mrt': nr[0], 'mrt_m': nr[1],
            'dead': bool(goneflag), 'new': k in NEWset, 'ns': bool(x.get('ns')),
            'lat': x['latlng'][0], 'lng': x['latlng'][1], 'url': x.get('url') or f"https://sale.591.com.tw/home/house/detail/2/{x['id']}.html"}
rowsm = [maprow(x, 'A') for x in A] + [maprow(x, 'B') for x in B]
json.dump(rowsm, open(D + '/map5a3.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('MAP_ROWS', len(rowsm))
print('PDF_DONE', out, os.path.getsize(out), 'bytes | A', len(A), '| B', len(B), '| deadA', nA_dead, 'deadB', nB_dead, '| 附錄甲', len(b_over), '乙', len(b_nospec), '丙', len(b_gone))
