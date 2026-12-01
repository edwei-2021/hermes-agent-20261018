# 任務5A 步驟2：本地初篩——591建物形態=公寓（Ed定義）＋住宅type=2＋總價≤3000萬＋非新建
# 零預篩：不做價位帶/路段/行政區篩選；形態與價格是 Ed 明文條件。剔除全部留帳。
import json, os
from collections import Counter
OUT = os.path.expanduser('~/Task5/data/t5a')
rows, seen = [], set()
audit = Counter()
for _fn in ('台北市_1113.jsonl', '台北市.jsonl', '台北市_v2.jsonl'):  # 1113 最新快照優先（同 id 取新價）
  for ln in open(f'{OUT}/{_fn}', encoding='utf-8'):
    try: t = json.loads(ln)
    except Exception: continue
    hid = t['houseid']
    if hid in seen: continue           # 雙進程並跑可能重複
    seen.add(hid)
    audit['總件數'] += 1
    if t.get('type') != '2': audit['非住宅'] += 1; continue
    if t.get('is_newhouse'): audit['新建案'] += 1; continue
    # 注意：BFF 列表不回傳 build_purpose/shape_name（全 None）→ 形態覆核一律在詳情端（同 3D 做法），列表層不可預篩形態
    try:
        p = float(t.get('price') or 0)
    except Exception:
        p = 0
    if not (0 < p <= 3000): audit['總價>3000萬或0'] += 1; continue
    rows.append({'id': hid, 'price': p, 'unit_list': t.get('unitprice'),
                 'district': t.get('section_name'), 'address': t.get('address') or t.get('street_name') or '',
                 'name': t.get('community_name') or t.get('title') or '', 'floor': t.get('floor') or '',
                 'tag': t.get('tag') or [], 'area_list': t.get('area')})
json.dump(rows, open(f'{OUT}/cand.json', 'w'), ensure_ascii=False)
json.dump(dict(audit), open(f'{OUT}/audit_cand.json', 'w'), ensure_ascii=False)
print('池', audit['總件數'], '→ 公寓候選', len(rows))
print('排除:', dict(audit))
