import json, collections, os
D=os.path.expanduser('~/Task1119A/data')
sale=[json.loads(l) for l in open(D+'/hsx_sale.jsonl')]
rent=[json.loads(l) for l in open(D+'/hsx_rent_raw.jsonl')]
bs=[r for r in sale if r.get('section_name')=='寶山鄉']
brr=[r for r in rent if '寶山' in (r.get('addr','')+r.get('title','')+r.get('info',''))]
print('sale total',len(sale),'baoshan',len(bs))
print('rent total',len(rent),'baoshan',len(brr))
print('shape:', collections.Counter(r.get('shape_name') for r in bs).most_common())
print('purpose:', collections.Counter(r.get('build_purpose') for r in bs).most_common())
print('rent prices empty:', sum(1 for r in brr if not r.get('price')))
ed=[r for r in bs if '愛迪生' in (r.get('address') or '')+(r.get('title') or '')+(r.get('street_name') or '')]
print('=== 寶山 sale 愛迪生路 掛牌', len(ed))
for r in ed:
    print(r['houseid'], r.get('build_purpose'), r.get('shape_name'), r.get('price'),'萬', r.get('unitprice'), r.get('floor'), (r.get('address') or '')[:34], r.get('is_newhouse'), r.get('title')[:24])
ed2=[r for r in brr if '愛迪生' in (r.get('addr','')+r.get('title','')+r.get('info',''))]
print('=== 寶山 rent 愛迪生路', len(ed2))
for r in ed2: print(r['id'], r['price'], (r.get('addr') or '')[:32], r['title'][:30], r['info'][:60])
ed3=[r for r in rent if '愛迪生' in (r.get('addr','')+r.get('title','')+r.get('info',''))]
print('rent 愛迪生(全縣)', len(ed3))
for r in ed3[:10]: print(r['id'], r['price'], (r.get('addr') or '')[:34], r['title'][:30])
