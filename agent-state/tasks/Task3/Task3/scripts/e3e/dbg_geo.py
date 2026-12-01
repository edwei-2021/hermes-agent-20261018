import sys, os, pickle
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB
H, L = pickle.load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))
cand = [x for x in L if x.get('_dist') in ('鳳山區', '前鎮區')][:3]
db = DoorDB()
for x in cand:
    addr = (x.get('土地位置建物門牌') or '').replace(' ', '')
    print('addr=', repr(addr))
    full = addr if addr.startswith('高雄') else '高雄市' + addr
    try:
        g = db.geo(full)
        print('  geo:', g)
    except Exception as e:
        print('  EXC:', type(e).__name__, e)
