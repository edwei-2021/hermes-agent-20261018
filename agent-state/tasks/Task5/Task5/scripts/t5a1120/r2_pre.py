# 組裝待抓清單（1120）：cand ∪ cand5 − det快取（DoorDB預篩已廢：路段行政區歸屬不可靠，教訓11-21）
import json, glob, os
B = os.path.expanduser('~/Task5/data/t5a1120')
cand = json.load(open(B + '/cand.json', encoding='utf-8'))
cand5 = json.load(open(B + '/cand5.json', encoding='utf-8'))
cand_ids = {str(c['id']) for c in cand}
c5 = {str(c['id']) for c in cand5} | {i for i in cand_ids if i.startswith('10')}
have = set()
for fp in sorted(glob.glob(f'{B}/det_*.jsonl')):
    for ln in open(fp, encoding='utf-8'):
        try:
            have.add(str(json.loads(ln)['id']))
        except Exception:
            pass
need = sorted((cand_ids | c5) - have, key=int)
json.dump(need, open(B + '/needfetch.json', 'w'), ensure_ascii=False)
print(f'NEEDFETCH {len(need)}（已有詳情 {len(have)}）')
