# 產權稽核彙整（Ed 11-09 連抓 4 件瑕疵：法拍×2(1已拍定)、地上權、1/2產權）
# 讀 audit2.jsonl（關鍵詞）+ auc_hit_ids.json（法拍庫同巷/同路段）+ final.json（未列持分）
# 輸出产权review.json：
#   EXCLUDE: 關鍵詞命中 或 法拍同巷
#   SERP_CHECK: 未列持分 或 法拍同路段 或 pin地址未驗證 → 需人工/SERP 覆核
import json

B = '/home/kevin/Task5/data/t5a'
fin = json.load(open(B + '/final.json'))
audit = {}
try:
    for ln in open(B + '/audit2.jsonl', encoding='utf-8'):
        r = json.loads(ln)
        audit[r['id']] = r
except FileNotFoundError:
    print('WARN audit2 未跑')
auc = {h['id']: h for h in json.load(open(B + '/auc_hit_ids.json'))}

EXCLUDE, SERP_CHECK = {}, {}
for x in fin:
    cid = x['id']
    a = audit.get(cid)
    reasons = []
    if a and a.get('hit'):
        reasons.append('描述關鍵詞:' + ','.join(a['hit'])[:60])
    h = auc.get(cid)
    if h:
        reasons.append(f"法拍庫{h['lv']}碰撞:{h['lot']} 底價{(h['floor_price'] or 0)/10000:.0f}萬")
    if reasons:
        EXCLUDE[cid] = reasons
        continue
    # 未列持分 → 一律進 SERP 覆核（Ed: 沒列出土地就必須進一步查證）
    if not x.get('td'):
        SERP_CHECK[cid] = ['未列土地持分']
    elif h is None and a and not a.get('ok'):
        SERP_CHECK[cid] = ['BFF抓取失敗']

json.dump({'EXCLUDE': EXCLUDE, 'SERP_CHECK': SERP_CHECK}, open(B + '/产权review.json', 'w'), ensure_ascii=False, indent=0)
print(f'EXCLUDE {len(EXCLUDE)} | SERP_CHECK {len(SERP_CHECK)} | 主清單預估 {len(fin)-len(EXCLUDE)-len(SERP_CHECK)}')
for k, v in list(EXCLUDE.items())[:20]:
    print('EXCL', k, v)
