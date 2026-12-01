# 任務3E：#14 自強一路119巷 土地價值估算
# 方法A：最近段實價土地中位（地段調整）
# 方法B：透天實價房地分離反推（造價 20萬/坪、年折舊率法）
# 交叉驗證：開價 − 建物殘值
import json, os, pickle, math, statistics as st
B = os.path.expanduser('~/Task3/data/e3e')
CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))

seg = json.load(open(B+'/seg_med.json'))
near = sorted([(v['km'], k, v) for k, v in seg.items() if v['km'] is not None])[:8]
print('=== 最近段地價（3年內實價土地，元/坪）===')
for km, k, v in near:
    print(f'  {k}段 {km}km n={v["n"]} 中位{v["med"]:,} (p25 {v["p25"]:,} p75 {v["p75"]:,})')

H, L = pickle.load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))
print('H keys:', [k for k in H[0].keys()])
