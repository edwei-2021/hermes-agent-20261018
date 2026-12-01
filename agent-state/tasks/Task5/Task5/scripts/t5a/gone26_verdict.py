# 判定 26 件下架原因：成交地址=本件(門牌或面積吻合) → 疑似已售；否則無直接證據
import json, re, os
B = os.path.expanduser('~/Task5/data/t5a')
gone = json.load(open(B + '/gone26.json'))
deals = {d['id']: d['deals'] for d in json.load(open(B + '/gone26_deals.json'))}
old = json.load(open(B + '/old130.json'))

def num(s):
    m = re.search(r'(\d+)(?:之(\d+))?號', s or '')
    return (m.group(1), m.group(2) or '') if m else None

sold, nodirect, unsure = [], [], []
for g in gone:
    o = old.get(g['id'], {})
    addr_full = o.get('addr') or g.get('addr') or ''
    qz = o.get('qz') or g.get('qz')
    gate = num(addr_full)
    hits = []
    for d in deals.get(g['id'], []):
        ad = d['ad']
        dg = num(ad)
        m_gate = bool(gate and dg and gate == dg)
        m_area = False
        if qz and d.get('area'):
            try:
                m_area = abs(float(d['area']) - qz * 3.3) / (qz * 3.3) < 0.09 and '公寓' in (d.get('type') or '')
            except Exception:
                pass
        if m_gate or m_area:
            hits.append({'how': '門牌' if m_gate else '面積', **d})
    if hits:
        sold.append({'id': g['id'], 'road': g['road'], 'price': g['price'], 'hits': hits})
        print(f"{g['id']} {g['road']} 掛{g['price']}萬 → 疑似已成交: " + '; '.join(
            f"{h['ym']} {h['ad']} {h['tp_wan']}萬({h['how']})" for h in hits))
    elif deals.get(g['id']):
        nodirect.append(g['id'])
        print(f"{g['id']} {g['road']} 掛{g['price']}萬 → 同巷他號有成交，本件地址無(114/11~115/10)")
    else:
        unsure.append(g['id'])
        print(f"{g['id']} {g['road']} 掛{g['price']}萬 → 整巷近3季零成交")
print(f'\n汇总: 疑似已售 {len(sold)} | 同巷有成交但本件地址無 {len(nodirect)} | 整巷零成交 {len(unsure)}')
json.dump({'sold': sold, 'nodirect': nodirect, 'zero': unsure}, open(B + '/gone26_verdict.json', 'w'), ensure_ascii=False, indent=0)
