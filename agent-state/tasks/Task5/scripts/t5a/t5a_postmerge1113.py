# 11-13 重組後處理：① 恢復 Ed 特別放行件（11-11 兩件，需仍在售）② 標題含 '#' 新件轉查證章
import json, os
B = os.path.expanduser('~/Task5/data/t5a')
main = json.load(open(B + '/main.json'))
verify = json.load(open(B + '/verify.json'))
excluded = json.load(open(B + '/excluded.json'))
snap = {}
for ln in open(B + '/台北市_1113.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        snap[str(r['houseid'])] = r
    except Exception:
        pass
have = {str(x['id']) for x in main} | {str(x['id']) for x in verify}
# ① 特別放行
kept = []
for sp in json.load(open(B + '/specials_keep_1113.json')):
    sid = str(sp['id'])
    if sid in have:
        continue  # 管線已自然收錄
    if sid in snap:
        kept.append(sid)
        main.append({**sp, 'special': 1, 'note_1113': 'Ed 11-11 特別放行；11-13 重掃仍在售'})
    else:
        excluded.append({'id': sp['id'], 'addr': sp.get('addr', ''),
                         'why': '11-13 重掃掛牌已消失（前版為 Ed 特別放行件，號碼作廢）'})
# ② '#' 法拍線索（11-12 章四口徑之自動前置）
moved = []
for x in list(main):
    t = (snap.get(str(x['id']), {}) or {}).get('title') or ''
    if '#' in t and str(x['id']) not in {str(a) for a in json.load(open(B + '/auc_ch.json'))}:
        main.remove(x)
        moved.append(str(x['id']))
        verify.append({**x, 'vwhy': '標題含「#」號（11-12 法拍線索口徑），待法拍平台逐案比對'})
# ④ small 旗標依新快照 qz 重算（qz 覆核後可能已 ≥18，舊旗標須清除；qz=0 缺值保留）
for x in main:
    if x.get('small'):
        q = float(x.get('qz') or 0)
        if q >= 18:
            x['small'] = 0
            x['note'] = (x.get('note', '') + '｜small 旗標依 11-13 覆核 qz 解除（新權狀≥18）').strip('｜')
json.dump(main, open(B + '/main.json', 'w'), ensure_ascii=False)
print('small 解除:', sum(1 for x in main if not x.get('small') and 'small 旗標' in x.get('note', '')))
# ③ 覆核確認下架者強制剔出（即使殘留於聯集池/舊明細快取）
dead = {str(e['id']) for e in json.load(open(B + '/gone_in_report_1113.json'))} if os.path.exists(B + '/gone_in_report_1113.json') else set()
if dead:
    for x in list(main):
        if str(x['id']) in dead:
            main.remove(x)
            excluded.append({'id': x['id'], 'addr': x.get('addr', ''), 'why': '11-13 覆核確認已下架（m.591＋桌面頁雙通道 404），號碼作廢'})
    for x in list(verify):
        if str(x['id']) in dead:
            verify.remove(x)
            excluded.append({'id': x['id'], 'addr': x.get('addr', ''), 'why': '11-13 覆核確認已下架（查證章件），號碼作廢'})
json.dump(main, open(B + '/main.json', 'w'), ensure_ascii=False)
json.dump(verify, open(B + '/verify.json', 'w'), ensure_ascii=False)
json.dump(excluded, open(B + '/excluded.json', 'w'), ensure_ascii=False)
print('特別放行回歸主清單:', kept, '| #號轉查證:', moved)
