# 下架件兩線追查：A線＝1120池同段地址核心 另掛（存活驗證）；B線＝標註需人工
# 輸入：status1120.json（dead）∩ 前版成員；輸出 gonedetail1120.json + gone_in_report_1120.json
import json, os, re, time, requests
B = os.path.expanduser('~/Task5/data/t5a1120')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
prev = json.load(open(B + '/prev_ids.json'))
status = json.load(open(B + '/status1120.json'))
grp = {}
for g in ('NORMAL', 'SPECIAL', 'B', 'VERIFY'):
    for i in prev[g]:
        grp[i] = g
addr_of = {}
for f, g in (('prev_main.json', 'A'), ('prev_sel5.json', 'B'), ('prev_verify.json', 'V')):
    for x in json.load(open(B + '/' + f, encoding='utf-8')):
        addr_of[str(x['id'])] = x
# 1120 池索引
pool = {}
for ln in open(B + '/台北市_1120.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    pool[str(r['houseid'])] = r
sec_pool = {}
for hid, r in pool.items():
    sec_pool.setdefault((r.get('section_name') or ''), []).append(r)

def core(a):
    t = re.sub(r'[\d]+', '', str(a or ''))
    return re.sub(r'[0-9巷弄號之\-]', '', t)

def alive(hid):
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                         params={'id': hid}, headers=H, timeout=20).json()
        w = j.get('ware') or {}
        return bool(w.get('id')) and w.get('state') in (None, 1)
    except Exception:
        return False

out = {}
gone_list = []
dead_prev = [i for i in prev['ALL'] if status.get(i) == 'dead']
for n, cid in enumerate(dead_prev, 1):
    x = addr_of.get(cid) or {}
    a = x.get('addr') or ''
    sec = None
    for s in sec_pool:
        if s and s in a:
            sec = s; break
    hits = []
    if sec:
        ck = core(a)
        for r in sec_pool.get(sec, []):
            rid = str(r['houseid'])
            if rid == cid or rid in status and status[rid] == 'dead':
                continue
            ra = r.get('address') or ''
            if ck and len(ck) >= 3 and ck in core(ra) and rid not in prev['ALL']:
                if alive(rid):
                    hits.append({'id': rid, 'title': (r.get('title') or '')[:40],
                                 'url': f"https://sale.591.com.tw/home/house/detail/2/{rid}.html",
                                 'confirmed': True})
            if len(hits) >= 2:
                break
    out[cid] = {'relist': hits}
    gone_list.append({'id': int(cid) if cid.isdigit() else cid, 'addr': a, 'grp': grp.get(cid, '')})
    if n % 10 == 0:
        json.dump(out, open(B + '/gonedetail1120.json', 'w'), ensure_ascii=False)
        print(f'GONE {n}/{len(dead_prev)}', flush=True)
    time.sleep(0.5)
json.dump(out, open(B + '/gonedetail1120.json', 'w'), ensure_ascii=False)
json.dump(gone_list, open(B + '/gone_in_report_1120.json', 'w'), ensure_ascii=False)
print('GONEDETAIL_DONE dead', len(dead_prev), 'relist命中', sum(1 for v in out.values() if v['relist']))
