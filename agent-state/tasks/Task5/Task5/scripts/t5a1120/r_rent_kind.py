# 重抓 591 租盤「租賃型態」類別（整層住家/獨立套房/分租套房/雅房/整棟/共生公寓…）
# 輸出 rent_kind.jsonl（可續跑）；舊池 kind 正則漏「分租套房」「雅房」致 590 筆空白
import requests, re, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA}
B = os.path.expanduser('~/Task5/data/t5a1120')
shard, nsh = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
ids = []
data = json.load(open(B + '/rent_ids_3r.json'))
for sec, arr in data.items():
    for x in arr:
        ids.append(x)
done = set()
if os.path.exists(B + '/rent_kind.jsonl'):
    for ln in open(B + '/rent_kind.jsonl', encoding='utf-8'):
        try:
            done.add(str(json.loads(ln)['id']))
        except Exception:
            pass
todo = [x for i, x in enumerate(ids) if x not in done and i % nsh == shard]
f = open(B + '/rent_kind.jsonl', 'a', encoding='utf-8')
fail = 0
pat = re.compile(r'(整層住家|整棟|獨立套房|分租套房|共生公寓|雅房|店面|倉庫|車位|其他|辦公商用)')
for n, x in enumerate(todo, 1):
    ok = False
    for a in range(3):
        try:
            h = requests.get(f'https://rent.591.com.tw/{x}', headers=H, timeout=20).text
            if len(h) < 60000:
                fail += 1
                f.write(json.dumps({'id': x, 'kind': 'DEAD'}) + '\n')
                ok = True
                break
            u = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), h)
            m = re.search(r'台北市.{1,8}?區(' + pat.pattern + r')', u)
            kind = m.group(1) if m else ''
            if not kind:
                # 後備： breadcrumbs/種別欄順序取第一個類別詞
                m2 = pat.search(u)
                kind = m2.group(1) if m2 else ''
            f.write(json.dumps({'id': x, 'kind': kind}, ensure_ascii=False) + '\n')
            ok = True
            break
        except Exception:
            time.sleep(1.5 + a)
    if not ok:
        fail += 1
    if n % 25 == 0:
        f.flush()
        print(f'shard{shard} {n}/{len(todo)} fail={fail}', flush=True)
    time.sleep(0.35)
f.close()
print(f'KIND_SHARD{shard}_DONE {len(todo)} fail={fail}', flush=True)
