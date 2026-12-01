# 任務3D 重作 步驟1：候選生成——零 geo、零比率預篩
# 規則：僅用列表頁硬性欄位過濾；geo/距離判定全部推到詳情 pin 之後；
#       漏標透天靠 floor 訊號攔截（華廈/公寓但「整棟」賣 → 也進詳情複核）。
import json, os, re

SRC = os.path.expanduser('~/Task3/data/scan_1107/高雄市.jsonl')
OUT = os.path.expanduser('~/Task3/data/d3r')
os.makedirs(OUT, exist_ok=True)
TT_SHAPES = {'透天厝', '別墅', '洋房'}

rows, n_all = [], 0
seen = set()
for ln in open(SRC, encoding='utf-8'):
    r = json.loads(ln)
    n_all += 1
    if str(r.get('type')) != '2' or r.get('is_newhouse'):
        continue
    hid = str(r['houseid'])
    if hid in seen:
        continue
    seen.add(hid)
    p = r.get('price') or 0
    if p <= 0 or p > 1800:              # 無下限（原100萬下限取消）
        continue
    age = r.get('houseage')
    if age is not None and age > 40:    # 空 age 不排，留詳情確認
        continue
    fl = str(r.get('floor') or '')
    shape = (r.get('shape_name') or '').strip()
    sig_tt = shape in TT_SHAPES
    sig_whole = bool(re.search(r'整棟|整層|整棟頂樓加蓋', fl))
    if not (sig_tt or sig_whole):       # 既非透天形態、也非整棟訊號 → 不可能是透天
        continue
    a = r.get('area')
    if a is not None and a / 3.3057855 <= 10:   # 列表面積>10坪寬鬆下限（門檻15坪留詳情端）
        continue
    rows.append({'id': hid, 'district': r['section_name'], 'address': r.get('address') or '',
                 'name': r.get('title') or '', 'price': p,
                 'ping_list': round((a or 0) / 3.3057855, 2) if a else None,
                 'age': age, 'shape_list': shape, 'floor_list': fl,
                 'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html'})

json.dump(rows, open(OUT + '/cand.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print('掃描行', n_all, '→ 候選', len(rows))
print('形態來源：', Counter('列表透天類' if r['shape_list'] in TT_SHAPES else '整棟訊號(誤標補捕)' for r in rows))
print('行政區分佈 top12：', Counter(r['district'] for r in rows).most_common(12))
