# 任務3E：#14（鳳山自強一路119巷 40.07坪 2FRC透天 開價1680萬 屋齡20年）土地價值
import json, os, pickle, math, sys, statistics as st
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB
B = os.path.expanduser('~/Task3/data/e3e')
CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))
H, L = pickle.load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))
db = DoorDB()
COST_SQM = 60500  # 20萬/坪 公設造價（含基礎・室內装修水準）＝元/㎡
LIFE = 50
rows, ratios = [], []
gc = {}
for x in H:
    typ = x.get('建物型態') or ''
    if not any(t in typ for t in ('透天', '別墅', '洋房')):
        continue
    if x.get('_dist') not in ('鳳山區', '前鎮區'):
        continue
    mat = x.get('主要建材') or ''
    if '鋼骨' not in mat and '鋼筋' not in mat and 'R2' not in mat:
        continue
    lsqm = float(x.get('土地移轉總面積平方公尺') or 0)
    bsqm = float(x.get('建物移轉總面積平方公尺') or 0)
    psqm = float(x.get('車位移轉總面積平方公尺') or 0)
    ptot = int(x.get('車位總價元') or 0)
    tot = int(x.get('總價元') or 0)
    if lsqm <= 0 or bsqm <= 0 or tot <= 0:
        continue
    if '車位' in (x.get('交易標的') or '') or (x.get('備註') or '') != '':
        # 有備註（含特殊交易）排除一半雜訊；保留含車位但可扣者
        pass
    addr = (x.get('土地位置建物門牌') or '').replace(' ', '')
    if not addr:
        continue
    full = addr if addr.startswith('高雄') else '高雄市' + addr
    if full not in gc:
        try:
            gc[full] = db.geo(full)
        except Exception:
            gc[full] = None
    g = gc[full]
    if not g:
        continue
    km = hav(CTR, (g[0], g[1]))
    if km > 5.0:
        continue
    # 屋齡
    ym = str(x.get('建築完成年月') or '')
    yr = 0
    ok = False
    for tok in ym.replace('/', ' ').split():
        t = tok.strip()
        if t.isdigit() and len(t) == 7:
            yr = 1911 + int(t[:3]); ok = True; break
        if t.isdigit() and len(t) in (4, 5):
            m = int(t) % 100 if len(t) == 5 else 0
            roc = int(t[:3]) if len(t) == 5 else int(t[:2]) if int(t[:2]) < 100 else 0
            yr = 1911 + roc
            ok = True
            break
        if t.isdigit() and len(t) == 3:
            yr = 1911 + int(t)
            ok = True
            break
    if not ok:
        continue
    age = 2026 - yr
    if not (8 <= age <= 45):
        continue
    lping = lsqm / 3.3057855
    bping = bsqm / 3.3057855
    ratio = bping / lping
    ratios.append((round(ratio, 2), age))
    if not (0.5 <= ratio <= 4.5):
        continue  # 土地過大=農地型、過小=持分
    dep = min(0.7, max(0.3, age / LIFE))
    bval = COST_SQM * (1 - dep) * bsqm
    land_total = tot - ptot - bval
    if land_total <= 0:
        continue
    unit_land = land_total / lping  # 元/坪
    rows.append({'addr': full, 'km': round(km, 2), 'age': age, 'lping': round(lping, 1),
                 'bping': round(bping, 1), 'ratio': round(ratio, 2), 'tot': tot,
                 'land_unit': round(unit_land)})
rows.sort(key=lambda r: r['km'])
u = sorted(r['land_unit'] for r in rows)
json.dump(rows, open(B + '/split_rows.json', 'w'), ensure_ascii=False)
rr = [x[0] for x in ratios]
print(f'=== 方法B 房地分離（5km RC透天實價 n={len(rows)}）===')
print(f'土地實價單價 元/坪: p25={u[len(u)//4]:,} 中位={st.median(u):,.0f} p75={u[len(u)*3//4]:,}')
near3 = [r['land_unit'] for r in rows if r['km'] <= 1.5]
if near3:
    n3 = sorted(near3)
    print(f'1.5km 內 n={len(near3)} 中位={st.median(n3):,.0f}')
print(f'建物/土地坪數比: 中位={st.median(rr):.2f} p25={sorted(rr)[len(rr)//4]:.2f} p75={sorted(rr)[len(rr)*3//4]:.2f} (n={len(rr)})')
for r in rows[:10]:
    print(f"  {r['km']}km 屋齡{r['age']} 土{r['lping']}坪 建{r['bping']}坪 比{r['ratio']} 總{r['tot']//10000}萬 → 地價{r['land_unit']:,}/坪  {r['addr'][:34]}")
