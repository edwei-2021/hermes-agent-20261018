import json,os,re
D=os.path.expanduser('~/Task1119A/data')
lv=json.load(open(D+'/lvr_baoshan.json'))
sale=[r for r in lv['sale'] if r['標的']!='土地']
import collections
forms=collections.Counter((r['完成'] or 'EMPTY')[:9] for r in sale[:2000])
print(forms.most_common(8))
r0=[r for r in sale if '愛迪生路９９巷６' in r['地址']]
print(json.dumps(r0,ensure_ascii=False)[:500])
rr=[r for r in lv['rent'] if r.get('租金月')][:3]
print('rent sample:',json.dumps([{'租金月':x['租金月'],'addr':x['地址'][:18],'型':x['型態']} for x in rr],ensure_ascii=False))
print('comps.py 租金月 patch present:', '租金月' in open(os.path.expanduser('~/Task1119A/scripts/comps.py')).read())
