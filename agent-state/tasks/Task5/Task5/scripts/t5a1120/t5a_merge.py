# 任務5A 三軌合併（Ed 11-10 規則）
# 主清單：td已登 + 關鍵詞乾淨 + ≥2房 + pin誠實
# 法拍進行中章：SERP/法拍庫證實、仍在拍賣程序、產權全部
# 查證章：未列持分且SERP乾淨＋無格局資料件
# 附錄：排除清單（號碼作廢）
import json, re

B = '/home/kevin/Task5/data/t5a1120'
fin = json.load(open(B + '/final.json'))
audit = {}
for ln in open(B + '/audit2.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    audit[r['id']] = r
lay = {}
for ln in open(B + '/layout.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    lay[r['id']] = r
sv = json.load(open(B + '/serp_verdict.json'))
CLUE = {int(k): v for k, v in sv['AUCTION_CLUE'].items()}

# 法拍進行中章：已定性件
AUC_CH = {21088776: {
    'case': '臺北地院 115年度司執字第048892號', 'round': '第1拍', 'bid_date': '2026-11-10',
    'floor_price': '3,825萬', 'target': '新生南路一段140巷9號1樓（建物90.8㎡＝27.47坪）',
    'own': '全部（產權完整）', 'deliver': '拍定後點交',
    'note': '591掛牌2,448萬/27.45坪，坪數與法拍標的相符，疑同標的（法拍程序進行中）'}}
# 已定性排除（SERP 案件級線索但非「在售+全部」）：號碼作廢
AUC_EXCL = {
    21047085: '法拍（北投珠海路161巷6號1樓，已於pick以假pin排區外）',
    21004384: 'SERP法拍案件級命中：三民路95巷9號3樓（House-Info）',
    20897279: 'SERP法拍案件級命中：三民路95巷9號3樓（同路段）',
    20928900: 'SERP法拍案件級命中：光復南路17巷40號2樓（耀星法拍）',
    21196343: 'SERP法拍命中：吳興街284巷20弄50號4樓＋法拍庫同路段(112司執75485)',
    21161918: 'SERP法拍命中：富錦街2號9樓（House-Info）',
    21145706: 'SERP法拍命中：農安街2巷18號2樓（四拍流標）',
    20993597: 'SERP法拍命中：新東街9巷20號1樓（耀星法拍）',
    20883106: 'SERP法拍命中：新東街9巷20號1樓（耀星法拍）',
    21166843: 'SERP法拍命中：光復北路230巷17號16樓（優室法拍，高樓層疑他案）'}

MAIN, VERIFY, EXCLUDED = [], [], []
for x in fin:
    cid = x['id']
    a, l = audit.get(cid), lay.get(cid)
    if cid in AUC_CH:
        continue
    if cid in AUC_EXCL:
        EXCLUDED.append({'id': cid, 'addr': x['addr'], 'why': AUC_EXCL[cid]})
        continue
    if a and a.get('hit'):
        EXCLUDED.append({'id': cid, 'addr': x['addr'],
                         'why': '標題/描述產權線索:' + ','.join(sorted(set(a['hit'])))[:40]})
        continue
    if l and l.get('room') is not None and l['room'] < 2:
        EXCLUDED.append({'id': cid, 'addr': x['addr'], 'why': f"格局{l['layout']}（套房/1房，非公寓）"})
        continue
    if not x.get('td'):
        VERIFY.append({**x, 'vwhy': '未列土地持分；SERP查無法拍案件級命中'})
        continue
    if not l or l.get('room') is None:
        VERIFY.append({**x, 'vwhy': '591未登格局，無法確認≥2房'})
        continue
    MAIN.append(x)

json.dump(MAIN, open(B + '/main.json', 'w'), ensure_ascii=False)
json.dump(VERIFY, open(B + '/verify.json', 'w'), ensure_ascii=False)
json.dump(EXCLUDED, open(B + '/excluded.json', 'w'), ensure_ascii=False)
json.dump(AUC_CH, open(B + '/auc_ch.json', 'w'), ensure_ascii=False)
print(f'主清單 {len(MAIN)} | 查證章 {len(VERIFY)} | 法拍章 {len(AUC_CH)} | 排除 {len(EXCLUDED)} | 總 {len(fin)}')
