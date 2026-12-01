# 任務5B 步驟7：最終選定（合併 audit5b＋elev5b 覆核；章節最終化；法拍線索獨立帳）
import json, os, re, collections
B = os.path.expanduser('~/Task5B/data/t5b')
raw = json.load(open(B + '/sel5b_raw.json'))
excl = json.load(open(B + '/excl5b.json'))
_had = {e['id'] for e in excl}
aud = {}
p = B + '/audit5b.jsonl'
if os.path.exists(p):
    for ln in open(p, encoding='utf-8'):
        try:
            r = json.loads(ln); aud[r['id']] = r
        except Exception: pass
elev = {}
p = B + '/elev5b.jsonl'
if os.path.exists(p):
    for ln in open(p, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): elev[r['id']] = r
        except Exception: pass

AUCWORDS = re.compile(r'法拍|拍賣|法院|查封|強制執行|金拍|銀拍|債權|標售')
USEWORD = re.compile(r'使用權|地上權')
out, auc, stats = [], [], collections.Counter()
for x in raw:
    a = aud.get(x['id']) or {}
    e = elev.get(x['id']) or {}
    hits = a.get('hit') or []
    import html as _h
    rmk_clean = re.sub(r'\[/?[^\]]*\]', ' ', _h.unescape(a.get('rmk', '')))
    blob = f"{a.get('title','')} {rmk_clean}"
    if e.get('sold') or e.get('off_shelf'):
        stats['已售出/下架'] += 1
        if x['id'] not in _had: excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'), 'reason': 'HTML 覆核：已售出或已下架'})
        continue
    # '#' 規則限標題本體（BBCode 色碼 #0070c0 曾誤中 remark）
    if AUCWORDS.search(blob) or ('#' in (a.get('title') or '')):
        stats['法拍線索'] += 1
        auc.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'addr': x['addr'],
                    'name': x['name'], 'title': a.get('title') or x.get('title'),
                    'hit': hits, 'sec': x.get('sec'), 'latlng': x.get('latlng'),
                    'chap_src': x['chap']})
        continue
    if USEWORD.search(blob) and not re.search(r'無使用問題|非使用權', blob):
        stats['使用權/地上權'] += 1
        if x['id'] not in _had: excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
              'reason': f'使用權/地上權線索（{",".join(hits) or "HTML"}）——非完整產權，剔除'})
        continue
    hard = [h for h in hits if re.match(r'持分|共有權|應有部分|部分產權|二分之一|三分之一|四分之一|[123]/[234]', h)]
    if hard and not re.search(r'土地持分|含持分', blob[:0] or ''):
        # 土地「應有部分/持分」屬非完整產權；但 591 慣例「土地持分」正常——僅攔建物持分語境
        if re.search(r'(建物|房屋).{0,6}(應有部分|持分)|應有部分.{0,6}(建物|房屋)|持分房屋|房屋持分', blob):
            stats['建物持分'] += 1
            if x['id'] not in _had: excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
                  'reason': f'建物持分（{",".join(hits)}）——非完整產權，剔除'})
            continue
    # 電梯最終化
    if x['elev'] != 'yes':
        if '電梯' in (e.get('elev_ctx') or '') and '無電梯' not in (e.get('elev_ctx') or ''):
            x['elev'] = 'yes'
            if x['qz'] > 15:
                x['chap'] = 'ch3'
            else:
                stats['電梯但≤15坪'] += 1
                if x['id'] not in _had: excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
                      'reason': f'HTML 證實電梯・權狀{x["qz"]}≤15坪'})
                continue
    else:
        if x['qz'] <= 15:
            stats['電梯章權狀≤15'] += 1
            continue
    room = x.get('room')
    if room in (None, 0) and e.get('room_html'):
        x['room'] = e['room_html']
    if x.get('room') in (1, '1'):
        stats['1房排除'] += 1
        if x['id'] not in _had: excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'), 'reason': '1房'})
        continue
    x['reserved'] = bool(e.get('reserved'))
    out.append(x)

out.sort(key=lambda v: (v['unit'], v['id']))
json.dump(out, open(B + '/sel5b.json', 'w'), ensure_ascii=False, indent=1)
json.dump(excl, open(B + '/excl5b.json', 'w'), ensure_ascii=False, indent=1)
json.dump(auc, open(B + '/auc5b_lead.json', 'w'), ensure_ascii=False, indent=1)
print('sel5b:', len(out), collections.Counter(x['chap'] for x in out))
print('stats:', dict(stats))
print('法拍線索待查證:', len(auc), [x['id'] for x in auc])
print('excl5b 共', len(excl))
