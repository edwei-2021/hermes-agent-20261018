# 5A-4c 第二步：對 ≤10坪(含未標坪數) 套房抓詳情 pin → rent3k_pins.jsonl（可續跑、分片）
import requests, re, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA}
B = os.path.expanduser('~/Task5/data/t5a4c')
shard, nsh = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
rows = [json.loads(l) for l in open(B + '/rent3k_list.jsonl', encoding='utf-8')]
todo = rows  # 列表坪數不可靠，全量抓詳情
done = set()
if os.path.exists(B + '/rent3k_pins.jsonl'):
    for ln in open(B + '/rent3k_pins.jsonl', encoding='utf-8'):
        try: done.add(str(json.loads(ln)['id']))
        except Exception: pass
todo = [r for i, r in enumerate(todo) if r['id'] not in done and i % nsh == shard]
print('todo', len(todo), flush=True)
f = open(B + '/rent3k_pins.jsonl', 'a', encoding='utf-8')
for n, r in enumerate(todo, 1):
    got = None
    for a in range(3):
        try:
            h = requests.get(f'https://rent.591.com.tw/{r["id"]}', headers=H, timeout=20).text
            if len(h) < 60000:
                got = {'dead': 1}; break
            u = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), h)
            rent = re.search(r'"price":(\d+)', u)
            pg = re.search(r'"([\d.]+)坪"', u)
            shape = re.search(r'"(電梯大樓|住宅大樓|華廈|公寓|透天厝|套房|店面|事務所|其他)"', u)
            kind = re.search(r'(整層住家|獨立套房|分租套房|分套房|分層式|整棟|雅房)', u)
            pin = re.search(r'"([\u4e00-\u9fff][^"]{2,30})",\s*"(2[2-5]\.[0-9]{4,})",\s*"(12[0-9]\.[0-9]{4,})",\s*"(?:距房屋約)?', u)
            age = re.search(r'此房屋在(\d+)天前發佈', u)
            got = {'rent': int(rent.group(1)) if rent else None,
                   'ping': float(pg.group(1)) if pg else r.get('ping'),
                   'shape': shape.group(1) if shape else '',
                   'kind2': kind.group(1) if kind else '',
                   'addr': pin.group(1) if pin else '',
                   'lat': float(pin.group(2)) if pin else None,
                   'lng': float(pin.group(3)) if pin else None,
                   'age_days': int(age.group(1)) if age else None}
            break
        except Exception:
            time.sleep(2 + a)
    rec = dict(r); rec.update(got or {'err': 1})
    f.write(json.dumps(rec, ensure_ascii=False) + '\n'); f.flush()
    if n % 25 == 0: print(f'{n}/{len(todo)}', flush=True)
    time.sleep(0.35)
f.close()
print('PIN_DONE', flush=True)
