# Ed 11-10 新規則：① 權狀<18坪 標 small 類 ② 小公寓且持有土地<3坪 → 排除
# ③ 產生全量對照清單 cases_targets.json（主清單全部＋查證章＋法拍章）
import json
B = '/home/kevin/Task5/data/t5a'
main = json.load(open(B + '/main.json'))
verify = json.load(open(B + '/verify.json'))
excl = json.load(open(B + '/excluded.json'))

kept, cut = [], 0
for x in main:
    x['small'] = (x['qz'] or 99) < 18
    if x['small'] and x.get('td') is not None and x['td'] < 3:
        excl.append({'id': x['id'], 'addr': x['addr'],
                     'why': f"小公寓（權狀 {x['qz']} 坪<18）且持有土地僅 {x['td']} 坪<3 坪，依規則不考慮"})
        cut += 1
    else:
        kept.append(x)
json.dump(kept, open(B + '/main.json', 'w'), ensure_ascii=False)
json.dump(excl, open(B + '/excluded.json', 'w'), ensure_ascii=False)
for x in verify:
    x['small'] = (x['qz'] or 99) < 18
json.dump(verify, open(B + '/verify.json', 'w'), ensure_ascii=False)
n_small_main = sum(1 for x in kept if x['small'])
print(f"小公寓排土地<3坪: {cut} 件 | 主清單 {len(kept)}（小公寓 {n_small_main}／一般 {len(kept)-n_small_main}）")
print(f"查證章小公寓: {sum(1 for x in verify if x['small'])}/{len(verify)}")

auc = list(json.load(open(B + '/auc_ch.json')).keys())
targets = ([str(x['id']) for x in kept] + [str(x['id']) for x in verify] + auc)
json.dump(targets, open(B + '/cases_targets.json', 'w'))
print('對照全量目標:', len(targets))
