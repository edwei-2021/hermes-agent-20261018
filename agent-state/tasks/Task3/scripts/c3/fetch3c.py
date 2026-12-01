# 抓 591 土地詳情頁：權狀坪(土地面積)、土地類型、段名、使用分區、lat/lng。增量、可重啟。
import json, os, re, subprocess, sys, time

B = os.path.dirname(os.path.abspath(__file__))
CF = f'{B}/detail3c.json'
UA = 'Mozilla/5.0 (X11; Linux x64_64) AppleWebKit/537.36'
detail = json.load(open(CF)) if os.path.exists(CF) else {}

def fetch(url):
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '-L', '--max-time', '20', url],
                           capture_output=True, text=True, timeout=25).stdout
    except Exception:
        return 'RETRY'
    if len(h) < 20000 or '頁面不存在' in h[:5000]:
        return None   # 下架
    v = dict.fromkeys(('ping', 'ltype', 'duan', 'zone', 'll'))
    for m in re.finditer(r'"name":"([^"]{1,8})","value":"([^"]{1,60})"', h):
        k, val = m.group(1), m.group(2)
        if k == '土地面積':
            try: v['ping'] = float(val)
            except Exception: pass
        elif k == '土地類型': v['ltype'] = val
        elif k == '段名' and val: v['duan'] = val
        elif k == '地段' and val and not v['duan']: v['duan'] = val
        elif k == '使用分區': v['zone'] = val
    if not v['duan']:
        m = re.search(r'使用分區：([^<"]{1,30})', h)
        if m: v['zone'] = (v['zone'] or '') + '，' + m.group(1)
    m = re.search(r'"latitude":\s*([0-9.]+)', h)
    n = re.search(r'"longitude":\s*([0-9.]+)', h)
    if m and n:
        la, lo = float(m.group(1)), float(n.group(1))
        if 22.0 < la < 23.6 and 119.6 < lo < 121.0:
            v['ll'] = [la, lo]
    if v['duan'] and not v['duan'].endswith('段') and len(v['duan']) <= 6:
        v['duan'] += '段'
    return v

def main():
    cands = json.load(open(f'{B}/cands3c.json'))
    urls = []
    seen = set()
    for city, cv in cands.items():
        for grp in ('A', 'B'):
            for r in cv[grp]:
                if r['url'] not in seen:
                    seen.add(r['url']); urls.append(r['url'])
    todo = [u for u in urls if u not in detail]
    done = 0
    for u in todo:
        v = fetch(u)
        if v == 'RETRY':
            time.sleep(2)
            v = fetch(u)
            if v == 'RETRY': v = None
        detail[u] = v
        done += 1
        if done % 25 == 0:
            json.dump(detail, open(CF, 'w'), ensure_ascii=False)
            print(f'{done}/{len(todo)} ok={sum(1 for x in detail.values() if x)}', flush=True)
        time.sleep(0.5)
    json.dump(detail, open(CF, 'w'), ensure_ascii=False)
    print(f'FETCH DONE {done}/{len(todo)} total={len(detail)} ok={sum(1 for x in detail.values() if x)}')

if __name__ == '__main__':
    main()
