# 1127A 補樓層：591 租賃詳情頁 SEO blob 之引號 F token（"2F"）→ data/rent_floor.jsonl（append-only、可中斷續跑）
# 範圍＝1km 內套房（rent_591.json）＋ rent_591_nopin.json 全部；節流 2.2s、429 退避 45s
import sys, os, json, time, re, subprocess
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *

OUTF = D + 'rent_floor.jsonl'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36'

ids = []
for f in ('rent_591.json', 'rent_591_nopin.json'):
    try:
        for r in json.load(open(D + f, encoding='utf-8')):
            if '套房' not in str(r.get('型態') or ''):
                continue
            dm = r.get('距離m')
            if f == 'rent_591.json' and not (isinstance(dm, (int, float)) and dm <= 1000):
                continue
            hid = str(r.get('id'))
            if hid not in ids:
                ids.append(hid)
    except FileNotFoundError:
        pass

done = set()
try:
    for ln in open(OUTF, encoding='utf-8'):
        try:
            d = json.loads(ln)
            if d.get('floor') or d.get('gone'):
                done.add(str(d['id']))
        except Exception:
            pass
except FileNotFoundError:
    pass

todo = [i for i in ids if i not in done]
print('suite ids', len(ids), 'cached', len(done), 'todo', len(todo), flush=True)
ok = miss = 0
with open(OUTF, 'a', encoding='utf-8') as fh:
    for n, hid in enumerate(todo, 1):
        body = ''
        for att in range(3):
            p = subprocess.run(['curl', '-s', '-m', '20', '-L', '-A', UA,
                                'https://m.591.com.tw/v2/rent/' + hid,
                                '-w', r'\n@@%{http_code}'], capture_output=True, text=True)
            out = p.stdout or ''
            code = out.rsplit('@@', 1)[-1].strip() if '@@' in out else '?'
            body = out.rsplit('\n@@', 1)[0]
            if code == '200' and len(body) > 20000:
                break
            if code == '404':
                break
            time.sleep(45 if code == '429' else 8)
        m = re.search(r'"(\d{1,2}(?:-\d{1,2})?F)"', body.replace('\\u002F', '/'))
        fl = m.group(1) if m else None
        if not fl:
            CN = {'一':'1','二':'2','三':'3','四':'4','五':'5','六':'6','七':'7','八':'8','九':'9'}
            m2 = re.search(r'"([一二三四五六七八九十]{1,3}[Bd]?樓)"', body)
            if m2:
                t = m2.group(1).replace('B', '').replace('d', '')[:-1]
                if t.startswith('十'):
                    v = 10 + (CN.index(t[1]) + 1 if len(t) > 1 else 0)
                elif len(t) > 1 and t[1] == '十':
                    v = (CN.index(t[0]) + 1) * 10 + (CN.index(t[2]) + 1 if len(t) > 2 else 0)
                else:
                    v = CN.index(t[0]) + 1
                fl = str(v) + 'F'
        if not fl:
            m3 = re.search(r'"floor":"(\d{1,2})[Ff]?樓?"', body)
            if m3:
                fl = m3.group(1) + 'F'
        rec = {'id': hid, 'floor': fl, 'f2': 1}
        if code == '404':
            rec['gone'] = 1
        fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
        fh.flush()
        if fl:
            ok += 1
        else:
            miss += 1
        if n % 20 == 0:
            print(n, '/', len(todo), 'ok', ok, 'miss', miss, flush=True)
        time.sleep(2.2)
print('done. ok', ok, 'miss', miss, flush=True)
