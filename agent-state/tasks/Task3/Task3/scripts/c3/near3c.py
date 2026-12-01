# 3C 實價分母：同段同使用類別近3年（Ed 11-03 二修正典，3b 同鏈）。輸出 near3c.json {url:{med,n,lv,top3,side}}
import json, os, re, sys, pickle, collections

D = lambda p: os.path.expanduser(p)
B = os.path.dirname(os.path.abspath(__file__))
CITY = {'台南市': 'tn', '高雄市': 'ks'}
WIN = 1121104

def ymd(s):
    try: return int(str(s))
    except Exception: return 0

def land_side_of_pool(r):
    if r.get('非都市土地使用編定') or r.get('非都市土地使用分區'):
        z = (r.get('非都市土地使用分區') or '') + (r.get('非都市土地使用編定') or '')
        if any(k in z for k in ('農', '田', '林', '園', '牧', '養')): return '農林'
        if any(k in z for k in ('住宅', '建工', '工業', '商', '村', '住', '建築')): return '建地'
        return '非都其他'
    u = r.get('都市土地使用分區') or ''
    if any(k in u for k in ('農', '田', '林', '園', '牧', '養')): return '農林'
    if any(k in u for k in ('住宅', '建工', '工業', '商', '村', '住', '建築', '工')): return '建地'
    return '都市其他' if u else None

SIDE_MAP = {'農林': 'O', '建地': 'B'}

def side_final(det, pre):
    t = (det.get('zone') or '') + '|' + (det.get('ltype') or '')
    if any(k in t for k in ('山坡', '林', '農', '養殖', '漁', '牧', '田', '旱', '遊憩', '風景', '殯', '墓', '河川', '排水', '水利', '國土保安', '交通', '道路', '使用分區：無')): return 'O'
    if any(k in t for k in ('建築', '住宅', '商業', '工業', '特定事業', '倉儲', '村', '市場')): return 'B'
    return pre

def main(city):
    cands = json.load(open(f'{B}/cands3c.json'))[city]
    detail = json.load(open(f'{B}/detail3c.json'))
    _, L = pickle.load(open(f"{D('~/.hermes/cache/lvr')}/lvr_{CITY[city]}.pkl", 'rb'))
    pool_by = collections.defaultdict(list)
    for q in L:
        if ymd(q.get('交易年月日')) < WIN: continue
        u, p = q.get('_unit'), q.get('_ping')
        if not u or not p or u <= 0 or p <= 0: continue
        pool_by[q.get('鄉鎮市區')].append(q)
    out = {}
    seen = set()
    nok = nno = 0
    for grp in ('A', 'B'):
        for r in cands[grp]:
            url = r['url']
            if url in seen: continue
            seen.add(url)
            det = detail.get(url)
            if not det:
                continue
            side = side_final(det, r['side'])
            dk = det.get('duan')
            rec = {'side': side, 'duan': dk}
            vals, cand = [], []
            if dk:
                for q in pool_by.get(r['dist'], []):
                    ad = q.get('土地位置建物門牌') or ''
                    if not ad.startswith(dk) and dk not in ad: continue
                    ps = SIDE_MAP.get(land_side_of_pool(q))
                    if side and ps not in (side, None): continue
                    u, p = q.get('_unit'), q.get('_ping')
                    vals.append(u)
                    cand.append({'unit': round(u, 2), 'ping': round(p, 2),
                                 'ymd': ymd(q.get('交易年月日')), 'addr': ad,
                                 'id': q.get('編號') or q.get('编号') or '', 'pz': q.get('土地位置建物門牌') and (q.get('都市土地使用分區') or q.get('非都市土地使用編定') or '')})
            if len(vals) >= 3:
                vals.sort()
                cand.sort(key=lambda x: -x['ymd'])
                rec.update(med=round(vals[len(vals) // 2], 2), n=len(vals),
                           lv=f'同段同類3年({dk})', top3=cand[:3])
                nok += 1
            else:
                rec.update(med=None, n=len(vals), lv='同段參考不足', top3=[])
                nno += 1
            out[url] = rec
    old = {}
    if os.path.exists(f'{B}/near3c.json'):
        old = json.load(open(f'{B}/near3c.json'))
    old[city] = out
    json.dump(old, open(f'{B}/near3c.json', 'w'), ensure_ascii=False)
    print(city, 'near done ok', nok, 'insufficient', nno)

if __name__ == '__main__':
    for c in sys.argv[1:] or ['台南市', '高雄市']:
        main(c)
