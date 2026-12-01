import json, statistics
RL = json.load(open('/home/kevin/Task5/data/t5a/rents_live.json'))
ds = [it['dist'] for v in RL.values() for it in v['items']]
print('items', len(ds), 'med', int(statistics.median(ds)),
      '<=800m%', round(100 * sum(1 for d in ds if d <= 800) / len(ds)))
st = [c for c in RL.values() if any('套房' in it['type'] for it in c['items'])]
print('targets w/ studio rows:', len(st))
