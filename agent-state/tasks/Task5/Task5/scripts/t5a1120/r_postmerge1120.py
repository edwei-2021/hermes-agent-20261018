# 組裝收尾（1120）：下架剔除＋gone清單 ＋ 特殊放行回補 ＋ '#'移覆核 ＋ 火拍檔沿用
import json, os, shutil
OLD = os.path.expanduser('~/Task5/data/t5a')
B = os.path.expanduser('~/Task5/data/t5a1120')
main = json.load(open(B + '/main.json', encoding='utf-8'))
sel5 = json.load(open(B + '/sel5.json', encoding='utf-8'))
ver = json.load(open(B + '/verify.json', encoding='utf-8'))
prev_main = json.load(open(B + '/prev_main.json', encoding='utf-8'))
status = json.load(open(B + '/status1120.json', encoding='utf-8')) if os.path.exists(B + '/status1120.json') else {}
dead = {k for k, v in status.items() if v == 'dead'}
# 1) 死件剔除出正文（僅前版成員＋本波成员中確認 dead 者）
gone = []
def isdead(x):
    return str(x['id']) in dead
gone += [{'id': x['id'], 'addr': x.get('addr'), 'grp': 'A'} for x in main if isdead(x)]
gone += [{'id': x['id'], 'addr': x.get('addr'), 'grp': 'B'} for x in sel5 if isdead(x)]
main = [x for x in main if not isdead(x)]
sel5 = [x for x in sel5 if not isdead(x)]
ver_kept, ver_gone = [], []
for x in ver:
    (ver_gone if isdead(x) else ver_kept).append(x)
gone += [{'id': x['id'], 'addr': x.get('addr'), 'grp': 'V'} for x in ver_gone]
ver = ver_kept
# 2) '#' 標題移覆核
mv = [x for x in main if '#' in str(x.get('title') or x.get('name') or '')]
main = [x for x in main if '#' not in str(x.get('title') or x.get('name') or '')]
for x in mv:
    x['why'] = '標題含#（同頁雷），覆核清單'
    ver.append(x)
# 3) 特殊放行回補（前版 special、仍上架、未在新章）
cur = {str(x['id']) for x in main} | {str(x['id']) for x in sel5} | {str(x['id']) for x in ver}
back = 0
for x in prev_main:
    cid = str(x['id'])
    if x.get('special') and cid not in cur and not x.get('small') and status.get(cid, 'alive') == 'alive':
        main.append(x)
        back += 1
# 4) 前版覆核清單成员若已上架且條件仍在 → 保持覆核（現由本波 pick 產出，不強制回補）
json.dump(main, open(B + '/main.json', 'w'), ensure_ascii=False)
json.dump(sel5, open(B + '/sel5.json', 'w'), ensure_ascii=False)
json.dump(ver, open(B + '/verify.json', 'w'), ensure_ascii=False)
json.dump(gone, open(B + '/gone_in_report_1120.json', 'w'), ensure_ascii=False)
for fn in ('auc_ch.json', 'auc34_zone.json'):
    if not os.path.exists(B + '/' + fn) and os.path.exists(OLD + '/' + fn):
        shutil.copy(OLD + '/' + fn, B + '/' + fn)
print(f'POSTMERGE main={len(main)} sel5={len(sel5)} verify={len(ver)} gone={len(gone)} #移={len(mv)} 特殊回補={back}')
