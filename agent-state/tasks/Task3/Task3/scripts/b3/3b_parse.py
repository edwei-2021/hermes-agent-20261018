# 任務3B：解析任務2法拍清單 md → 標的 json
# 用法: python3 3b_parse.py [日期]  (來源清單在 ~/purchase/，輸出 $B/targets_3b.json)
import json, os, re, sys

B = os.path.expanduser('~/.hermes/cache/scratch/b3')
os.makedirs(B, exist_ok=True)
D = lambda p: os.path.expanduser(p)
TODAY = sys.argv[1] if len(sys.argv) > 1 else '2026-11-02'
FILES = {
    ('台南市', '房屋'): D(f'~/purchase/法拍房屋清單(台南市)-{TODAY}.md'),
    ('高雄市', '房屋'): D(f'~/purchase/法拍房屋清單(高雄市)-{TODAY}.md'),
    ('台南市', '土地'): D(f'~/purchase/法拍土地清單(台南市)-{TODAY}.md'),
    ('高雄市', '土地'): D(f'~/purchase/法拍土地清單(高雄市)-{TODAY}.md'),
}
num = lambda s: float(s.replace(',', '')) if re.search(r'\d', s or '') else None

def parse(path, city, kind):
    out = {}
    dist = None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip()
        m = re.match(r'## (\S+?)（', ln)
        if m:
            dist = m.group(1).replace('臺南', '台南')
            continue
        if not ln.startswith('| ') or not dist:
            continue
        c = [x.strip() for x in ln.strip('|').split('|')]
        if len(c) < 15 or c[0] in ('#', '---') or set(c[0]) <= {'-'}:
            continue
        case, round_, date, loc, price, ping, zone, unit, mkt, dj, rr, why, bad, url = c[1:15]
        p = num(price); u = num(unit); pg = num(ping)
        if not p or not u:
            continue
        med = None
        mm = re.search(r'中位([\d,]+)元', mkt)
        if mm:
            med = num(mm.group(1))
        n3 = None
        mn = re.search(r'(\d+)筆', mkt)  # search 不是 match：土地格式「段內3年12筆」
        if mn:
            n3 = int(mn.group(1))
        row = {'city': city, 'kind': kind, 'district': dist, 'case': case, 'round': round_,
               'date': date, 'addr': loc.replace('臺南', '台南'), 'price': p, 'ping': pg,
               'zone': zone, 'unit': u, 'med': med, 'n3': n3, 'dj': dj, 'rr': rr,
               'why': why, 'bad': bad, 'url': url}
        # Ed 11-03：僅列100%持有（含基地）。不符合列（why欄非空）或權利範圍含「持分」者跳過——
        # 「全部・土地持分X%」（建物全部但基地共有持分）依 Ed 11-03 指示同樣不列出
        if (why and why not in ('—', '-', '－')) or ('持分' in rr):
            continue
        out.setdefault(url, row)
    return list(out.values())

res = {}
for (city, kind), path in FILES.items():
    rows = parse(path, city, kind)
    res[f'{city}-{kind}'] = rows
    print(f'{city}{kind}: {len(rows)} 件（去重後），有實價中位 {sum(1 for r in rows if r["med"])}')
json.dump(res, open(f'{B}/targets_3b.json', 'w'), ensure_ascii=False, indent=1)
print('PARSE DONE', sum(len(v) for v in res.values()))
