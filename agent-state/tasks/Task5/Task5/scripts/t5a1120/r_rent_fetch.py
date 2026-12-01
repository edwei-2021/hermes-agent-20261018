# 591租屋詳情頁 SSR 批次抽取 → rent_live_pool.jsonl（可續跑、3分片並行）
# 欄位: id, sec, rent(元/月), layout, ping, shape, kind(整層住家/獨立套房/分套房/整棟), addr(路段級), lat,lng(pin), age_days
import requests, re, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA}
B = os.path.expanduser('~/Task5/data/t5a1120')
shard, nsh = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
ids = []
data = json.load(open(B + '/rent_ids_3r.json'))
for sec, arr in data.items():
    for x in arr:
        ids.append((sec, x))
done = set()
if os.path.exists(B + '/rent_live_pool.jsonl'):
    for ln in open(B + '/rent_live_pool.jsonl', encoding='utf-8'):
        try:
            done.add(str(json.loads(ln)['id']))
        except Exception:
            pass
todo = [(s, x) for i, (s, x) in enumerate(ids) if x not in done and i % nsh == shard]
f = open(B + '/rent_live_pool.jsonl', 'a', encoding='utf-8')
fail = 0
for n, (sec, x) in enumerate(todo, 1):
    ok = False
    for a in range(3):
        try:
            h = requests.get(f'https://rent.591.com.tw/{x}', headers=H, timeout=20).text
            if len(h) < 60000:
                fail += 1
                ok = True  # 下架/不存在，記一筆不重試
                f.write(json.dumps({'id': x, 'sec': sec, 'dead': 1}, ensure_ascii=False) + '\n')
                break
            u = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), h)
            rent = re.search(r'"price":(\d+)', u)
            lay = re.search(r'"(\d+房\d*廳?\d*衛?)"', u)
            pg = re.search(r'"([\d.]+)坪"', u)
            shape = re.search(r'"(電梯大樓|住宅大樓|華廈|公寓|透天厝|套房|店面|事務所|其他)"', u)
            kind = re.search(r'台北市.{1,6}?區(整層住家|獨立套房|分套房|分層式|整棟)', u)
            pin = re.search(r'"([\u4e00-\u9fff][^"]{2,28})",\s*"(2[2-5]\.[0-9]{4,})",\s*"(12[0-9]\.[0-9]{4,})",\s*"距房屋約', u)
            age = re.search(r'此房屋在(\d+)天前發佈', u)
            addr = pin.group(1) if pin else ''
            rec = {'id': x, 'sec': sec,
                   'rent': int(rent.group(1)) if rent else None,
                   'layout': lay.group(1) if lay else '',
                   'ping': float(pg.group(1)) if pg else None,
                   'shape': shape.group(1) if shape else '',
                   'kind': kind.group(1) if kind else '',
                   'addr': addr,
                   'lat': float(pin.group(2)) if pin else None,
                   'lng': float(pin.group(3)) if pin else None,
                   'age_days': int(age.group(1)) if age else None}
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            ok = True
            break
        except Exception:
            time.sleep(1.5 + a)
    if not ok:
        fail += 1
    if n % 25 == 0:
        f.flush()
        print(f'shard{shard} {n}/{len(todo)} fail={fail}', flush=True)
    time.sleep(0.45)
f.close()
print(f'SHARD{shard}_DONE {len(todo)} fail={fail}', flush=True)
