# 任務5A 步驟3 v2：全量詳情抓取（僅 BFF 單請求/件；權狀坪數正典=ware.area，
# 與 HTML hid_area 同值已交叉驗證；info.1.Area 標示「權狀坪數」作第二來源核對）
# 電梯/下架/收訂等 HTML 覆核改在 t5a_elev.py 對入選件執行
import json, os, re, sys, time, requests

SHARD, NSHARD = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5/data/t5a1120')
cand = [{'id': int(c['id'] if isinstance(c, dict) else c)} for c in json.load(open(OUT + '/needfetch.json'))]
cand = [c for c in cand if c['id'] % NSHARD == SHARD]
CF = OUT + f'/det_1120_{SHARD}.jsonl'
done = {}
import glob as _g
for _fp in _g.glob(OUT + '/det_*.jsonl'):
    for ln in open(_fp, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):   # 抓通即算完成（車位/店面無權狀值屬正當缺值，不再重抓）
                done[r['id']] = r
        except Exception:
            pass

f = open(CF, 'a', buffering=1)

def fetch(hid):
    v = {'id': hid, 'ok': False}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                         params={'id': hid}, headers=H, timeout=25).json()
        inf = j.get('info') or {}
        loc = j.get('location') or {}
        w = j.get('ware') or {}
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        v['shape'] = (g('3', 'Shape') or '').strip()
        v['floor'] = g('2', 'Floor') or ''
        v['age'] = g('1', 'HouseAge') or ''
        v['addr'] = g('2', 'zAddress') or ''
        v['community'] = re.sub(r'<[^>]+>', '', g('2', 'Community') or '')
        v['purpose'] = g('3', 'Purpose') or ''
        v['is_renting'] = g('3', 'IsRenting') or ''
        # 電梯 key（若 591 有提供）
        for sec in inf.values():
            if not isinstance(sec, dict): continue
            for k, item in sec.items():
                if 'elevator' in k.lower() or '電梯' in k:
                    val = (item or {}).get('value') if isinstance(item, dict) else item
                    if val: v['elev_bff'] = str(val)
        # 權狀坪數正典：ware.area；第二來源 info.1.Area
        try:
            a = float(w.get('area') or 0)
            if 1 < a < 300:
                v['qz'] = a
        except Exception:
            pass
        # 土地持分坪數（Ed 11-09 新增主要指標：每坪土地均價＝總價÷持有土地）
        try:
            ga = float(w.get('groundarea') or 0)
            if 0 < ga < 500:
                v['td'] = ga
            else:
                v['td_missing'] = True
        except Exception:
            v['td_missing'] = True
        if w.get('ground_area_type'):
            v['gatype'] = str(w.get('ground_area_type'))
        m_area = re.search(r'([\d.]+)\s*坪', g('1', 'Area') or '')
        if m_area and v.get('qz'):
            if abs(float(m_area.group(1)) - v['qz']) > 0.05:
                v['area_mismatch'] = m_area.group(1)
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 24 < la < 26.5 and 119 < ln_ < 122.5:
                v['lat'], v['lng'] = la, ln_
        except Exception:
            pass
        v['state'] = w.get('state')
        wp = w.get('price')
        if wp:
            try: v['price_detail'] = float(wp)
            except Exception: pass
        pd_ = j.get('post_days')
        if pd_ is not None:
            try: v['post_days'] = int(pd_)
            except Exception: pass
        if j.get('status') not in (None, 1, '1'):
            v['bff_status'] = j.get('status')
        v['ok'] = True
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    return v

todo = [c for c in cand if c['id'] not in done]
print(f'[{SHARD}/{NSHARD}] 候選 {len(cand)}，已完成 {len(done)}，本輪 {len(todo)}', flush=True)
nfail = 0; consec = 0; slp = 0.35
for i, c in enumerate(todo, 1):
    v = fetch(c['id'])
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if not v.get('ok'):   # 僅網路失敗才算 throttle 訊號（車位/店面無權狀值屬正常）
        nfail += 1; consec += 1
        if consec >= 3:
            print(f'  throttle? sleep 8s (consec={consec})', flush=True)
            time.sleep(8); consec = 0; slp = min(slp * 2, 3.0)
    else:
        consec = 0
    if i % 50 == 0:
        print(f'[{SHARD}] {i}/{len(todo)} fail={nfail} slp={slp}', flush=True)
    time.sleep(slp)
f.close()
rec = {}
for s in range(NSHARD):
    p = OUT + f'/det_{s}.jsonl'
    if not os.path.exists(p): continue
    for ln in open(p, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):
                rec[r['id']] = r
        except Exception:
            pass
miss = [c['id'] for c in cand if c['id'] not in rec]
print('DONE 成功', len(rec), '失敗', len(miss), miss[:40], flush=True)
