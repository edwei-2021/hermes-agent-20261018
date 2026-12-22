import json
rows = [json.loads(l) for l in open('/home/kevin/Task1212/data/sale_pool.jsonl')]
it = rows[0]
print('stored keys:', sorted(it.keys()))
print(json.dumps(it, ensure_ascii=False)[:700])
