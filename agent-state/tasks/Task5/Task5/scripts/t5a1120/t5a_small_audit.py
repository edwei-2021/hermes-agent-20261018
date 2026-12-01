# 任務5A v6：小面積電梯章節 HTML 覆核（電梯文案／下架收訂／持分地上權車位法拍关键词／格局房數）
import json, os, re, time, requests

B = os.path.expanduser('~/Task5/data/t5a1120')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
cands = json.load(open(B + '/audit4.json'))
done = set()
fp = B + '/smallaudit.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):
                done.add(r['id'])
        except Exception:
            pass
CN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '單': 1}
KW = ('持分', '應有部分', '地上權', '法拍', '都更', '都更受理', '車位另計', '含車位')
with open(fp, 'a', encoding='utf-8') as f:
    todo = [x for x in cands if x['id'] not in done and x['id'] % int(os.environ.get('A4NSHARD', '1')) == int(os.environ.get('A4SHARD', '0'))]
    print(f'待覆核 {len(todo)}', flush=True)
    slp = 1.1
    for i, x in enumerate(todo, 1):
        hid = x['id']
        v = {'id': hid, 'ok': False}
        try:
            h = ''
            for t_ in range(5):
                r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
                                 headers={**H, 'Referer': 'https://sale.591.com.tw/'}, timeout=25)
                h = r.text
                if len(h) > 30000:
                    break
                time.sleep(2 + 2 * t_)
            if len(h) < 30000:
                v['err'] = f'short {len(h)}B'
            else:
                mt = re.search(r'<title>([^<]+)</title>', h)
                v['title'] = mt.group(1).strip() if mt else ''
                def extract_body(hh):
                    hh = re.sub(r'<script[\s\S]*?</script>', ' ', hh)
                    hh = re.sub(r'<style[\s\S]*?</style>', ' ', hh)
                    m2 = re.search(r'<body[\s\S]*', hh)
                    return m2.group(0)[:40000] if m2 else hh[:40000]
                body = extract_body(h)
                ctx = re.findall(r'.{8}電梯.{6}', body)
                hits = [c for c in ctx if '無電梯' not in c]
                v['elev_ctx'] = (hits[0].strip() if hits else ('無電梯' if '無電梯' in body else ''))
                v['reserved'] = '已收訂' in h[:40000]
                v['sold'] = '已售出' in h[:40000]
                v['off_shelf'] = ('此建案已下架' in h) or ('已下架' in h[:40000])
                v['kw'] = [k for k in KW if k in body]
                # 格局：title 与 隔間/格局 區
                seg = re.findall(r'([一二三四五六單1-6])\s*[房室]', body)
                rooms = []
                for s in seg:
                    rooms.append(CN.get(s, int(s) if s.isdigit() else 0))
                v['rooms_max'] = max(rooms) if rooms else None
                m = re.search(r'\"posttime\"\s*:\s*\"?(\d{10})', h)
                if m:
                    v['posttime'] = int(m.group(1))
                v['ok'] = True
        except Exception as e:
            v['err'] = str(e)[:80]
        f.write(json.dumps(v, ensure_ascii=False) + '\n')
        if i % 10 == 0:
            print(f'{i}/{len(todo)}', flush=True)
        time.sleep(slp)
print('SMALLAUDIT DONE', flush=True)
