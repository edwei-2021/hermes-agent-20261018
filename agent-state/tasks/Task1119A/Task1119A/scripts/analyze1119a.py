import json, os, statistics as st, unicodedata, re
D=os.path.expanduser('~/Task1119A/data')
C=json.load(open(D+'/comps.json'))
S=C['sale']; R=C['rent']; H=C['h591']
def yr(x):
    c=x.get('完成') or ''
    if re.match(r'^[1-9]\d{7}$', c): return int(c[:3])+1911
    if re.match(r'^20\d{6}$', c): return int(c[:4])
    return 0
def f(v):
    try: return float(v)
    except: return 0.0
def clean(x):
    b=x.get('備註','') or ''
    return not any(k in b for k in ('親屬','合建','交換','_merge'))
tt=[x for x in S if x['km'] is not None and x['km']<=3.0 and ('透天' in (x['型態'] or '') or '別墅' in (x['型態'] or '')) and x.get('萬坪') and x['萬坪']>5 and clean(x)]
new=[x for x in tt if yr(x)>=2021]; mid=[x for x in tt if 2011<=yr(x)<2021]; old=[x for x in tt if 0<yr(x)<2011]
def wpct(pool):
    p=sorted(x['萬坪'] for x in pool)
    w=sum(f(x['建物㎡']) for x in pool)
    wa=sum(x['萬坪']*f(x['建物㎡']) for x in pool)/w if w else None
    return dict(n=len(pool), med=round(st.median(p),2) if p else None, mean=round(st.mean(p),2) if p else None, p25=round(p[len(p)//4],2) if p else None, p75=round(p[3*len(p)//4],2) if p else None, wavg=round(wa,2) if wa else None)
print('新屋(≥2021)', wpct(new))
print('中(2011-2020)', wpct(mid))
print('舊(<2011)', wpct(old))
big=[x for x in new if 200<=f(x['土地㎡'])<=400 and 250<=f(x['建物㎡'])<=500]
print('新屋同規模(地200-400建250-500㎡)', wpct(big))
for x in sorted(big,key=lambda z:z['km'])[:18]:
    print(f"  {x['km']:5.2f}km {x['addr'][:24]:26} {x['日']} {f(x['總價'])/1e4:6.0f}萬 {x['萬坪']:6.2f} 地{f(x['土地㎡'])/3.305785:5.1f}坪 建{f(x['建物㎡'])/3.305785:5.1f}坪 {yr(x)} {x['非都'][:6]}{x['編'][:6]} {x['案號'][:20]}")
print('--- 愛迪生路 lvr 買賣 ---')
for x in sorted([y for y in S if '愛迪生' in unicodedata.normalize('NFKC',y['addr'])], key=lambda z:z['日']):
    print(f"  {x['日']} {x['addr'][:22]:24} {f(x['總價'])/1e4:6.0f}萬 萬坪{x['萬坪'] or 0:7.2f} 地{f(x['土地㎡'])/3.305785:5.1f} 建{f(x['建物㎡'])/3.305785:5.1f} {x['型態']} 層{x['層']}/{x['總層']} {x['備註'][:24]} {x['案號'][:20]}")
print('--- 愛迪生路 591掛牌 ---')
for x in [y for y in H if '愛迪生' in (y['addr']+y['title'])]:
    print(f"  591#{x['id']} {x['price']}萬 {x['shape']} {x['title'][:32]} {x['addr'][:20]} {x['unitprice']}/坪 km={x['km']}")
print('--- 租賃3km 透天/整棟 ---')
rr=[x for x in R if x['km'] is not None and x['km']<=3.0]
ttr=[x for x in rr if '透天' in (x['型態'] or '') or f(x['建物㎡'])>150]
mrs=sorted(int(f(x.get('租金月'))) for x in ttr if f(x.get('租金月'))>3000)
if mrs: print(f"n={len(mrs)} 中位={st.median(mrs)} P25={mrs[len(mrs)//4]} P75={mrs[3*len(mrs)//4]} 均值={round(st.mean(mrs))}")
for x in sorted(ttr,key=lambda z:z['km'])[:18]:
    print(f"  {x['km']:5.2f}km {x['addr'][:22]:24} {x['日'][:10]} 月租{str(x.get('租金月')):>7} 建{f(x['建物㎡'])/3.305785:6.1f}坪 地{f(x['土地㎡'])/3.305785:6.1f} {x['型態']} {x['案號'][:20]}")
json.dump({'new':new,'mid':mid,'old':old,'big':big,'rent3km':rr,'ttr':ttr}, open(D+'/analysis.json','w'), ensure_ascii=False)
