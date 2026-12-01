# 1119A 591 新竹縣全量掃描（BFF data.house_list 新結構）
import requests, json, time, os
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H={'User-Agent':UA,'Referer':'https://sale.591.com.tw/','Accept':'application/json'}
U='https://bff-house.591.com.tw/v1/web/sale/list'
OUT=os.path.expanduser('~/Task1119A/data/hsx_sale.jsonl')
BANDS=[(0,500),(500,1000),(1000,1500),(1500,2000),(2000,3000),(3000,99999)]
KEEP=('houseid','type','is_newhouse','title','region_name','section_name','street_name','price','unitprice','build_purpose','shape_name','floor','address','has_carport','price_has_carport','community_name','area','room','houseage','tag','company','posttime','is_pro_advertisement')
done=set()
if os.path.exists(OUT):
    for ln in open(OUT):
        try: done.add(json.loads(ln)['houseid'])
        except Exception: pass
f=open(OUT,'a',buffering=1)
rid=5
for lo,hi in BANDS:
    off,total=0,None
    while total is None or off<total:
        p={'type':2,'category':1,'regionid':rid,'price':f'{lo}_{hi}','firstRow':off,'shType':'list','sort':1}
        j=None
        for a in range(4):
            try:
                j=requests.get(U,params=p,headers=H,timeout=25).json()
                if j.get('status')==1: break
            except Exception: pass
            time.sleep(2+a*2)
        d=(j or {}).get('data') or {}
        lst=d.get('house_list') or []
        if total is None:
            total=int(d.get('total') or 0)
            print(f'{lo}-{hi} total={total}',flush=True)
        if not lst: break
        for x in lst:
            if not (lo<=float(x.get('price') or 0)<=hi): continue
            if x['houseid'] in done: continue
            done.add(x['houseid'])
            f.write(json.dumps({k:x.get(k) for k in KEEP},ensure_ascii=False)+'\n')
        off+=max(len(lst),1)
        time.sleep(0.35)
    print(f'{lo}-{hi} done off={off}',flush=True)
f.close()
print('SCAN_SALE_DONE total_lines=',sum(1 for _ in open(OUT)),flush=True)
