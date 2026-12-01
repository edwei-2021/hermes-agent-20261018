#!/usr/bin/env python3
# 1122L 深夜深度分析：補全縣市清單 + analyze 逐件（面積/地價/使用分區/市場）
import subprocess, json, os, time, re, glob

OUT = os.path.expanduser('~/purchase/raw_1122L')
ANA = os.path.expanduser('~/purchase/land100_an')
os.makedirs(ANA, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
TODAY = time.strftime('%Y-%m-%d')
MOUNTAIN = {'五峰鄉', '尖石鄉', '茂林區', '那瑪夏區', '桃源區', '和平區', '梅山鄉', '阿里山鄉', '滿州鄉'}
NEW_COUNTIES = ['新北市', '桃園市', '台中市', '基隆市', '宜蘭縣', '苗栗縣', '彰化縣', '南投縣',
                '雲林縣', '嘉義市', '嘉義縣', '屏東縣', '台東縣', '花蓮縣', '澎湖縣', '金門縣', '連江縣',
                '台北市', '台南市', '新竹市', '新竹縣', '高雄市']

def mcp(tool, args, tries=8):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": tool, "arguments": args}}
    for i in range(tries):
        r = subprocess.run(['curl', '-sS', '-m', '60', '-H', 'Content-Type: application/json',
                            '-H', 'Accept: application/json, text/event-stream',
                            '--data-binary', '@-', 'https://toestate.tw/mcp'],
                           input=json.dumps(body).encode(), capture_output=True)
        txt = r.stdout.decode('utf-8', 'ignore')
        if '額度' in txt:
            print('QUOTA wait', flush=True)
            time.sleep(600)
            continue
        for line in txt.splitlines():
            if line.startswith('data:'):
                try:
                    j = json.loads(line[5:].strip())
                    for it in (j.get('result', {}) or {}).get('content', []):
                        if it.get('type') == 'text':
                            try:
                                return json.loads(it['text'])
                            except Exception:
                                return {'raw': it['text']}
                except Exception:
                    pass
        time.sleep(3)
    return None

def pick(o, pats, cap=40):
    """深度撈欄位：回傳 {matched_key: value(截斷)}"""
    found = {}
    def walk(x, depth=0):
        if len(found) >= cap or depth > 8:
            return
        if isinstance(x, dict):
            for k, v in x.items():
                if any(p in str(k) for p in pats) and not isinstance(v, (dict, list)):
                    found[k] = str(v)[:120]
                elif any(p in str(k) for p in pats) and isinstance(v, list) and v and not isinstance(v[0], (dict, list)):
                    found[k] = str(v)[:200]
                walk(v, depth + 1)
        elif isinstance(x, list):
            for v in x[:6]:
                walk(v, depth + 1)
    walk(o)
    return found

# 1) 補其他縣市清單
for cy in NEW_COUNTIES:
    tag = f'{OUT}/land_{cy}.parsed.json'
    if os.path.exists(tag):
        continue
    res = mcp('get_foreclosures', {'county': cy, 'status': 'selling', 'kind': 'land',
              'rounds': '3,4,5+,應買', 'max_price': 1000000, 'hide_suspect': False,
              'sort': 'price', 'limit': 200})
    if res and res.get('items'):
        json.dump(res, open(tag, 'w', encoding='utf-8'), ensure_ascii=False)
    print('LIST', cy, len(res.get('items') or []) if res else 'FAIL', flush=True)
    time.sleep(1)

# 2) 合併候選（全部權利、開標日>=今日、非山地鄉）
cands = []
for f in glob.glob(f'{OUT}/*_land.json') + glob.glob(f'{OUT}/land_*.parsed.json'):
    j = json.load(open(f, encoding='utf-8'))
    for it in j.get('items') or []:
        fp = it.get('floor_price') or 0
        try: fp = float(fp)
        except Exception: fp = 0
        r = str(it.get('sale_round') or '')
        rn = r.replace('第', '').replace('拍', '')
        if not fp or fp >= 1000000 or float(it.get('land_share') or 0) < 1.0:
            continue
        if not (('應買' in r) or (rn.isdigit() and int(rn) >= 3)):
            continue
        if str(it.get('sale_date') or '') < TODAY:
            continue
        if (it.get('town') or '') in MOUNTAIN:
            continue
        cands.append(it)
seen = set()
uniq = []
for it in sorted(cands, key=lambda x: x.get('floor_price') or 0):
    k = it.get('lot_key')
    if k in seen:
        continue
    seen.add(k)
    uniq.append(it)
print('CANDIDATES', len(uniq), flush=True)
uniq = uniq[:150]

# 3) 逐件 analyze
KEYP = ['面積', '使用分區', '地價', '地目', '區段', '都市計畫', '單價', '中位', '總價', 'market',
        'median', 'land_value', 'area', '登記', '占用', '點交', '持分', '現值', 'rrange', '權利', '全部',
        'land_section', 'share']
res_all = []
for n, it in enumerate(uniq, 1):
    k = it['lot_key']
    fn = f"{ANA}/{re.sub(r'[^A-Za-z0-9_-]','_',k)}.json"
    if os.path.exists(fn):
        a = json.load(open(fn, encoding='utf-8'))
    else:
        a = mcp('analyze_foreclosure', {'lot_key': k, 'full_text': True})
        if a is None:
            print('ANA FAIL', k, flush=True)
            continue
        json.dump(a, open(fn, 'w', encoding='utf-8'), ensure_ascii=False)
        time.sleep(1.2)
    fields = pick(a, KEYP)
    # 使用分區從全文
    txt = json.dumps(a, ensure_ascii=False)
    m = re.findall(r'(住宅區|商業區|工業區|農業區|保护区|保護區|保护区区|特定農業區|一般農業區|森林區|景區|服務區|機關用地|道路用地|公園用地|保留地|保护区)', txt)
    res_all.append({'lot_key': k, 'county': it.get('county'), 'town': it.get('town'),
                    'addr': it.get('address_raw'), 'round': it.get('sale_round'),
                    'fp_wan': round((it.get('floor_price') or 0) / 10000, 1),
                    'date': it.get('sale_date'), 'delivery': it.get('check_label') or '',
                    'case': f"{it.get('court')}{it.get('case_year')}年度{it.get('case_word')}字第{it.get('case_no')}號",
                    'fields': fields, 'zone_hits': list(set(m))[:6]})
    if n % 10 == 0:
        print('ANA', n, len(uniq), flush=True)
json.dump(res_all, open(os.path.expanduser('~/purchase/land100_deep.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('DEEP_DONE', len(res_all))
