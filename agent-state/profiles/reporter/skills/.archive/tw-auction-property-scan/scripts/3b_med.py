# 任務3B 分母準備：行政區實價中位（Ed 11-03 確認②）
# 來源＝內政部實登 112S4–115S3 三年全量池 lvr_{tn,ks}.pkl（房屋+土地雙池，_unit 已為萬/坪）
import pickle, os, json, statistics
B = os.path.expanduser('~/.hermes/cache/scratch/b3')
LV = os.path.expanduser('~/.hermes/cache/lvr')
out = {}
for city, f in (('台南市', 'lvr_tn.pkl'), ('高雄市', 'lvr_ks.pkl')):
    bld, lnd = pickle.load(open(f'{LV}/{f}', 'rb'))
    for kind, pool in (('房屋', bld), ('土地', lnd)):
        by = {}
        for r in pool:
            u = r.get('_unit'); d0 = r.get('_dist')
            if not u or not d0:
                continue
            by.setdefault(d0, []).append(u)
        for d0, us in by.items():
            out[f'{city}|{d0}|{kind}'] = round(statistics.median(us) * 10000)  # 萬/坪→元/坪
        print(city, kind, 'districts:', len(by))
json.dump(out, open(f'{B}/med3b.json', 'w'), ensure_ascii=False)
print('keys:', len(out))
