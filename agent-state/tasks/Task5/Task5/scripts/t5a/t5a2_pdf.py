# 任務5A-2：標題強調「採光」×（公寓1-3樓 或 電梯建築）完整資訊 PDF
# 作法＝任務5A：沿用 t5a_pdf1113 之 item_block（附近實價3筆＋租賃3筆＋都更五軌查核＋591連結）
import json, os, re

SD = os.path.expanduser('~/Task5/scripts/t5a')
D = os.path.expanduser('~/Task5/data/t5a')
syspath_backup = None
src = open(SD + '/t5a_pdf1113.py', encoding='utf-8').read()
marker = "story = [Paragraph("
ns = {'__name__': '__t5a2_base__'}
import sys
sys.path.insert(0, SD)
os.chdir(D)
exec(compile(src[:src.index(marker)], 't5a_pdf1113_base', 'exec'), ns)

Paragraph = ns['Paragraph']; Spacer = ns['Spacer']; HRFlowable = ns['HRFlowable']
st_title = ns['st_title']; st_sub = ns['st_sub']; st_note = ns['st_note']
st_chap = ns['st_chap']; st_item = ns['st_item']; st_body = ns['st_body']
esc = ns['esc']; item_block = ns['item_block']; low_floor = ns['low_floor']
marks_of = ns['marks_of']; unit_yuan = ns['unit_yuan']
MAIN = ns['MAIN']; SE4 = ns['SE4']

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

A = [x for x in MAIN if '採光' in T(x) and low_floor(x.get('floor')) in (1, 2, 3)]
Bc = [x for x in SE4 if '採光' in T(x)]
A.sort(key=lambda x: x['unit'])
Bc.sort(key=lambda x: x['unit'])
today = ns['today']

def block(x, tag):
    para = []
    head = (f"{x['id']}{marks_of(x)}｜{x['price']:,.0f} 萬｜每坪 {round(unit_yuan(x['unit'])):,} 元｜"
            + (f"每坪土地 {x['td_unit']:,} 元（持有土地 {x['td']} 坪）" if x.get('td') else '每坪土地 —（未列持分）')
            + f"｜權狀 {x['qz']} 坪｜{esc(x['district'])} {esc(x['addr'])}")
    para.append(Paragraph(head, st_item))
    zone = '＋'.join(z.replace('第', '').replace('區域', '') for z in x.get('zones') or [''])
    age = esc(str(x.get('age') or '')).replace('屋齡', '')
    para.append(Paragraph(f"掛牌主題：{esc(T(x))}", st_body))
    para.append(Paragraph(f"{tag}｜樓層 {esc(str(x.get('floor') or ''))}｜屋齡 {age}｜區域：第{zone}區域"
                          + (f"｜建築形態 {esc(str(x.get('shape') or x.get('purpose') or ''))}" if x.get('shape') or x.get('purpose') else ''), st_body))
    tail = item_block(x, with_cases=True, show_head=False)
    para += getattr(tail, '_content', None) or getattr(tail, '_flowables', None) or [tail]
    from reportlab.platypus import KeepTogether
    return KeepTogether(para)

story = [Paragraph(f'任務5A-2｜標題強調「採光」之標的｜公寓 1-3 樓 {len(A)} 件＋電梯建築 {len(Bc)} 件', st_title),
         Paragraph(f'日期 {today}｜依任務5A 作法完整資訊：每件附附近 2 公里相似實價登錄 3 筆（3 年內，不足放寬至 4 公里）＋內政部實登租賃參考＋都更可能性五軌查核＋591 掛牌連結｜資料基線＝任務5A 11-13 全量重掃版（三園區 3 公里、總價 3,000 萬內）', st_sub), Spacer(1, 6)]
notes = [
    '【選取條件】① 591 掛牌標題含「採光」（含採光佳／三面採光／邊間採光／挑高採光等變體）；② 且為「無電梯公寓且現況樓層 1、2、3 樓」或「電梯建築（電梯大樓／華廈／電梯公寓）」二者之一。基線＝任務5A 正式版清單（第一章 136＋第三章電梯 333），故本報告件數為任務5A 清單之子集；5A 排除之物件（<18 坪公寓、1 房、法拍程序件）不在本報告範圍。',
    '【參考】基線中另有標題含「採光」但不符②條件者：4-5 樓頂層公寓 6 件、法拍查證章 4 件（20900144、20930997、21214784、20537037 等），未列入本報告。',
    '【排序】各章依每坪價格（總價÷權狀坪）低到高。編號為 591 完整掛牌代碼；【N樓・低樓層】【新增】沿用任務5A 11-13 標示。',
    '【注意】「採光」為仲介標題行銷用語，實際採光以現場會勘為準；同棟跨仲介複掛（如 21064797／21143735 京站同棟不同戶、21100610／21100495 同件複掛）已個別列示並註記。',
]
for n in notes:
    story.append(Paragraph(esc(n), st_note))
story.append(Spacer(1, 4))
story.append(HRFlowable(width='100%', thickness=0.7, color=ns['HexColor']('#999999')))

story.append(Paragraph(f'第一章｜無電梯公寓・1-3 樓・標題採光強調（{len(A)} 件）', st_chap))
for x in A:
    story.append(block(x, f"公寓・{low_floor(x.get('floor'))}樓"))
story.append(Paragraph(f'第二章｜電梯建築（電梯大樓/華廈/電梯公寓）・標題採光強調（{len(Bc)} 件）', st_chap))
for x in Bc:
    tag = '電梯・' + str(x.get('shape') or x.get('purpose') or '')
    note_dup = ''
    if str(x['id']) == '21143735':
        note_dup = '（與 21064797 同棟：京站轉運站大樓採光二房系列，不同戶/不同仲介）'
    if str(x['id']) == '21100495':
        note_dup = '（與 21100610 同件跨仲介複掛）'
    b = block(x, tag)
    story.append(b)
    if note_dup:
        story.append(Paragraph(esc('　※' + note_dup), st_body))

out = os.path.expanduser(f'~/HousePurchase/任務5A-2-採光強調-公寓低樓層與電梯大樓-{today}.pdf')
doc = ns['SimpleDocTemplate'](out, pagesize=ns['A4'], leftMargin=1.4 * ns['cm'], rightMargin=1.2 * ns['cm'], topMargin=1.2 * ns['cm'], bottomMargin=1.2 * ns['cm'])
doc.build(story)
print('PDF_DONE', out, os.path.getsize(out), 'bytes | A', len(A), '| B', len(Bc))
