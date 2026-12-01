# 信義掃描池載入器（報告端共用）：sinyi_load(city, mode='sale', pool591_rows=None)
# 回傳 591 相容列 list；預設剔除與 591 重疊者（路段core＋總價±3%），keep_all=True 保留全部。
import json, os, re, unicodedata

SINYI_DIR = os.path.expanduser('~/Task3/data/sinyi')

def _core(addr):
    a = unicodedata.normalize('NFKC', addr or '')
    a = re.sub(r'^[\u4e00-\u9fa5]{2}(?:市|縣)[\u4e00-\u9fa5]{1,3}(?:區|鄉|鎮|市)?', '', a)
    return re.sub(r'\d+.*$', '', a)

def _index591(rows):
    idx = {}
    for r in rows or []:
        c = _core(r.get('address') or '')
        if c:
            idx.setdefault(c, []).append(float(r.get('price') or 0))
    return idx

def overlaps(r, idx591, tol=0.03):
    c = _core(r.get('address') or '')
    p = float(r.get('price') or 0)
    if not c or not p: return False
    for q in idx591.get(c, []):
        if q and abs(q - p) / max(q, 1) < tol: return True
    return False

def load(city, mode='sale', pool591_rows=None, keep_all=False):
    path = f'{SINYI_DIR}/{city}_{mode}.jsonl'
    if not os.path.exists(path):
        return []
    idx = _index591(pool591_rows)
    seen, out = set(), []
    for ln in open(path):
        try: r = json.loads(ln)
        except Exception: continue
        if r['code'] in seen: continue
        seen.add(r['code'])
        r['houseid'] = 'SY-' + r['code']
        if r.get('address'):
            r['address'] = re.sub(r'(?:土地)?地坪.*$', '', r['address']).strip()
        for k in ('land_use', 'building_type', 'lane', 'section_name'):
            if r.get(k) == '--':
                r[k] = ''
        if r.get('land') and not r.get('land_use'):
            mm = re.search(r'(?:土地)?地坪[0-9.]+坪?[:：]?([^|（(]{2,20})', r['land'])
            if mm and mm.group(1).strip() not in ('--', ''):
                r['land_use'] = mm.group(1).strip()
        if r.get('price') and r.get('area'):
            r['_unit'] = round(r['price'] / r['area'], 2)
        r['_sinyi'] = True
        r['_overlap591'] = overlaps(r, idx)
        if not keep_all and r['_overlap591']: continue
        out.append(r)
    return out
