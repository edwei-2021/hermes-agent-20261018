# 共同任務1110A 擴充：任務5A v6 小面積電梯標的的都更五軌查核（僅新標的，不動舊 176 筆結果）
# 讀 ~/Task5/data/t5a1121/sel5.json → 追加至 data/1110a1120_tiered.json（備份後合併）
import json, os, re, time, glob, html as _html
import requests
D = '/home/kevin/Task5/data/t5a1120/'
B = 'https://www.historygis.udd.gov.taipei/arcgis/rest/services'
UA = {'User-Agent': 'hermes-research/1.0'}
sel = json.load(open(os.path.expanduser('~/Task5/data/t5a1121/sel5.json'), encoding='utf-8'))
targets = [{'id': str(x['id']), 'grp': 'elev5', 'district': x.get('district'),
            'addr': x.get('addr'), 'name': x.get('name') or '', 'lat': x['latlng'][0],
            'lng': x['latlng'][1], 'age': x.get('age')} for x in sel]
print('小面積電梯標的:', len(targets))

def J(url, params):
    try:
        r = requests.get(url, params=params, headers=UA, timeout=30)
        return r.json()
    except Exception:
        return None

# --- 地段號（sects.json 快取，只查新 id）
cache = json.load(open(D + 'sects.json', encoding='utf-8')) if os.path.exists(D + 'sects.json') else {}
for t in targets:
    if t['id'] in cache or not t['lat']:
        continue
    got = None
    for lid in (3, 2, 1, 0):
        d = J(f'{B}/Urban/Land/MapServer/{lid}/query',
              {'where': '1=1', 'geometry': f"{t['lng']},{t['lat']}", 'geometryType': 'esriGeometryPoint',
               'inSR': '4326', 'spatialRel': 'esriSpatialRelIntersects', 'outFields': 'SECT1,SECT2,TOWN',
               'f': 'json', 'outSR': '4326'})
        fs = (d or {}).get('features', [])
        if fs:
            a = fs[0]['attributes']
            got = f"{a.get('TOWN','')}|{a.get('SECT1','')}|{a.get('SECT2','')}"
            break
        time.sleep(0.3)
    cache[t['id']] = got
    time.sleep(1.2)
    print('sect', t['id'], got, flush=True)
json.dump(cache, open(D + 'sects.json', 'w', encoding='utf-8'), ensure_ascii=False)

# --- 更新地區 containment
feats = json.load(open(D + 'ua_polygons.json', encoding='utf-8'))
def pip(pt, poly):
    x, y = pt
    inside = False
    for ring in poly:
        j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]; xj, yj = ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
    return inside
def rings(g):
    if not g: return []
    if 'rings' in g: return g['rings']
    if 'paths' in g: return [p for p in g['paths']]
    return []
polys = []
for f in feats:
    rs = [r for r in rings(f['geometry']) if len(r) >= 3]
    if rs:
        polys.append((f['attributes'], rs))
for t in targets:
    hits = []
    if t['lat']:
        for a, rs in polys:
            if pip((t['lng'], t['lat']), rs):
                hits.append({'PROJNUM': a.get('PROJNUM'), 'PLANDES': a.get('PLANDES'),
                             'PLANDATE': a.get('PLANDATE'), 'PLANLEV': a.get('PLANLEV')})
    t['ua_hits'] = hits

# --- ALT01 核定案件
cases = []
for sub in ('rebuild', 'renovate'):
    for fp in glob.glob(f'/mnt/d/h-data/ur-pool/ALT01_國土署核定案件/{sub}/*.html'):
        h = open(fp, encoding='utf-8', errors='ignore').read()
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>', h, re.S):
            cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)]
            if len(cells) >= 4 and cells[0] in ('臺北市', '台北市'):
                cases.append({'yr': cells[1], 'name': cells[2], 'agent': cells[3], 'type': sub})
print('ALT01 北市核定案:', len(cases))
secre = re.compile(r'([\u4e00-\u9fa5]{2,4}段)(?:([\u4e00-\u9fa5一二三四五六七八九十]小段))?')
for t in targets:
    sc = cache.get(t['id']) or ''
    parts = sc.split('|') if sc else []
    sect = (parts[1] if len(parts) > 1 else '') + (parts[2] if len(parts) > 2 else '')
    t['sect'] = sect
    hits, near = [], []
    if sect:
        s1 = re.match(r'([\u4e00-\u9fa5]{2,4}段)', sect)
        for c in cases:
            m = secre.search(c['name'])
            if not m:
                continue
            csect = (m.group(1) + (m.group(2) or ''))
            if sect == csect:
                hits.append(c)
            elif s1 and csect.startswith(s1.group(1)) and len(sect) > len(s1.group(1)):
                near.append(c)
    t['case_hits'] = hits
    t['case_near'] = near

# --- 文字軌（R12/R04/R05）
FW = str.maketrans('０１２３４５６７８９', '0123456789')
def norm(s):
    s = str(s).translate(FW)
    s = re.sub(r'\s+', '', s)
    return s.replace('臺', '台')
def road_of(addr):
    s = re.sub(r'\s+', '', (addr or '')).replace('臺', '台')
    m = re.search(r'市(.{1,3}區)(.+)', s)
    if not m: return '', ''
    rest = m.group(2)
    mm = re.match(r'([\u4e00-\u9fa5]+?(?:路|街|大道|巷))(?:(\d+巷))?', rest)
    if not mm: return rest[:6], ''
    return mm.group(1), mm.group(2) or ''
texts = []
for tag, fp in (('R12', D + 'r12_text.jsonl'), ('R04', D + 'r04_text.jsonl')):
    try:
        for l in open(fp, encoding='utf-8'):
            d = json.loads(l)
            if d.get('text'):
                texts.append((tag, d['file'], norm(d['text'])))
    except FileNotFoundError:
        pass
for fp in glob.glob('/mnt/d/h-data/ur-pool/R05/cases/*.html'):
    t = re.sub(r'<[^>]+>', ' ', _html.unescape(open(fp, encoding='utf-8', errors='ignore').read()))
    texts.append(('R05', fp, norm(t)))
print('文字庫:', len(texts))
for t in targets:
    road, alley = road_of(t['addr'])
    hits = {'R12': [], 'R04': [], 'R05': []}
    if road and len(road) >= 3:
        for tag, f, tx in texts:
            if road in tx:
                dist = (t.get('district') or '').replace('市', '').replace('臺', '台')
                if alley and (road + alley in tx):
                    hits[tag].append({'file': f, 'lv': '巷級'})
                elif dist and dist in tx:
                    hits[tag].append({'file': f, 'lv': '同區路段級'})
    t['txt_hits'] = {k: v[:6] for k, v in hits.items() if v}

# --- 建築名比對（S）+ 分級
def norm2(s):
    return re.sub(r'[\s（）()【】\[\]]', '', '' + str(s)).replace('臺', '台')
def buildnames(cname):
    out = []
    for m in re.findall(r'[（(]([^（）()]{2,18})[)）]', cname):
        if re.search(r'大廈|大樓|住宅|社區|廣場|街屋|商城', m):
            out.append(m)
    return out
def age_of(t):
    a = t.get('age')
    try:
        a = int(str(a)[:4])
    except Exception:
        return None
    return a if 1900 < a < 2030 else None
for t in targets:
    t['build_age'] = age_of(t)
    tn = norm2(t.get('name') or '')
    t['name_hits'] = []
    for c in (t.get('case_hits') or []) + (t.get('case_near') or []):
        for bn in buildnames(c['name']):
            if norm2(bn) and tn and (norm2(bn) in tn or tn in norm2(bn)):
                t['name_hits'].append({'case': c, 'bn': bn})
                break
    if t['name_hits']: t['tier'] = 'S'
    elif t.get('case_hits'): t['tier'] = 'A'
    elif t.get('ua_hits'): t['tier'] = 'B'
    elif any(h['lv'] == '巷級' for k, v in (t.get('txt_hits') or {}).items() for h in v): t['tier'] = 'C'
    elif t.get('case_near'): t['tier'] = 'D'
    else: t['tier'] = 'E'
import collections
print(collections.Counter(t['tier'] for t in targets))

# --- 合併進 tiered（先備份）
tp = D + '1110a1120_tiered.json'
tiered = json.load(open(tp, encoding='utf-8'))
bak = D + '1110a1120_tiered.json.bak_pre_v6'
if not os.path.exists(bak):
    json.dump(tiered, open(bak, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
have = {str(t['id']) for t in tiered}
add = [t for t in targets if str(t['id']) not in have]
tiered.extend(add)
json.dump(tiered, open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('tiered 合併:', len(tiered), '(新增', len(add), ')')
