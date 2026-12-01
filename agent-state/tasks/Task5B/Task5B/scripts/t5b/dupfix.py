# 同件複掛修正：13件剔除/併掛、20896850換live連結、重建 sel5b/excl5b
import json, os, shutil

B = os.path.expanduser('~/Task5B/data/t5b')
shutil.copy(B + '/sel5b.json', B + '/sel5b_pre_dupfix.json')
sel = json.load(open(B + '/sel5b.json'))
excl = json.load(open(B + '/excl5b.json'))
S = {str(x['id']): x for x in sel}

DUPS = {  # 剔除id: 保留id
    '21050262': '20907550',
    '21017403': '20908997', '21081077': '20908997', '21223689': '20908997',
    '21090842': '20936483', '21182369': '20936483',
    '21067008': '20895160',
    '21225066': '21001046',
    '21061405': '20914480',
    '20953458': '20949751',
    '20996884': '20965211',
    '21217495': '21193234',
    '20920885': '20896850',
}
removed = 0
for did, keep in DUPS.items():
    x = S.pop(did, None)
    if x:
        excl.append({'id': int(did), 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
                     'reason': f'複掛（與 5B-{keep} 同件：同價同坪同樓，pin<200m，多仲介複掛）'})
        removed += 1
print('剔除複掛:', removed, '剩:', len(sel))

# 20896850 原掛牌已下架 → 同件換貼 live 20920885，編號保留
x = S.get('20896850')
if x:
    x['link_id'] = '20920885'
    x['note'] = '原掛牌(20896850)已下架，同件換貼 20920885（住商），編號保留'
sel = list(S.values())
json.dump(sel, open(B + '/sel5b.json', 'w'), ensure_ascii=False, indent=1)
json.dump(excl, open(B + '/excl5b.json', 'w'), ensure_ascii=False, indent=1)
ch1 = sum(1 for v in sel if v.get('chap') == 'ch1')
ch3 = sum(1 for v in sel if v.get('chap') != 'ch1')
print(f'ch1={ch1} ch3={ch3} excl={len(excl)}')
