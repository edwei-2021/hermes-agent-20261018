#!/usr/bin/env python3
# 1122L：從快篩 cache 挑「三拍起/應買＋底價<100萬＋權利全部＋開標日>=今日」短名單
import json, glob, os
from datetime import date

TODAY = '2026-11-22'
out = []
for f in glob.glob(os.path.expanduser('~/.hermes/data/auction_raw/*_land.json')):
    j = json.load(open(f, encoding='utf-8'))
    for it in j.get('items') or []:
        r = str(it.get('sale_round') or '')
        fp = it.get('floor_price') or 0
        try: fp = float(fp)
        except Exception: fp = 0
        if not fp or fp >= 1000000:
            continue
        rn = r.replace('第', '').replace('拍', '')
        ok_r = ('應買' in r) or rn.isdigit() and int(rn) >= 3
        if not ok_r:
            continue
        if float(it.get('land_share') or 0) < 1.0:
            continue  # 持分：Ed規則只列全部權利
        d = str(it.get('sale_date') or '')
        actionable = d >= TODAY
        out.append({'county': it.get('county'), 'town': it.get('town'),
                    'addr': it.get('address_raw'), 'round': r, 'fp_wan': round(fp / 10000, 1),
                    'date': d, 'delivery': it.get('check_label') or '', 'actionable': actionable,
                    'lot_key': it.get('lot_key'), 'case': f"{it.get('court')} {it.get('case_year')}年度{it.get('case_word')}字第{it.get('case_no')}號"})
out.sort(key=lambda x: (not x['actionable'], x['fp_wan']))
json.dump(out, open(os.path.expanduser('~/purchase/land100_shortlist.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
act = [x for x in out if x['actionable']]
print('全部(权利全部):', len(out), '| 仍可投(開標日>=今日):', len(act))
for x in act:
    print(x['county'], x['town'], x['round'], x['fp_wan'], '萬', x['date'], x['delivery'], '|', x['addr'])
