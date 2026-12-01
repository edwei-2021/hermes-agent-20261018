#!/usr/bin/env python3
# 591租屋列表爬蟲（curl 直抓 SSR HTML）→ rent_pool.json {區:{id:{road,ping,rent,lay,txt}}}
import re, json, time, os, urllib.request

UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36'}
P='/home/kevin/.hermes/cache/scratch/rent_pool.json'
pool=json.load(open(P)) if os.path.exists(P) else {}
DISTRICTS=[('鳳山區',268),('楠梓區',251),('左營區',253),('新興區',243),('林園區',270),
           ('鼓山區',247),('前金區',244),('小港區',252),('路竹區',259),('梓官區',264),
           ('茄萣區',282),('鳥松區',271)]

def fetch(url):
    req=urllib.request.Request(url,headers=UA)
    return urllib.request.urlopen(req,timeout=25).read().decode('utf-8','ignore')

def parse(h):
    out={}
    for m in re.finditer(r'href="https://rent\.591\.com\.tw/(\d{6,})"',h):
        cid=m.group(1)
        if cid in out: continue
        blk=h[max(0,m.start()-3000):m.start()+3000]
        t=re.sub(r'<[^>]+>','|',blk)
        t=re.sub(r'&[a-z]+;',' ',t)
        t=re.sub(r'\|+','|',t)
        road=re.search(r'([一-龥]{2,4}區)-([^\|<]{1,28}?)(?=\|)',t)
        ping=re.search(r'(\d+(?:\.\d+)?)\s*坪',t)
        rent=re.search(r'([\d,]{3,})\s*</?[^|]*?>?\|?元/月',t) or re.search(r'([\d,]{3,})\|元/月',t) or re.search(r'([\d,]{3,})元/月',t)
        lay=re.search(r'\d+房|套房|雅房|隔間套房',t)
        if not rent: continue
        out[cid]={'road':(road.group(2).strip() if road else ''),
                  'fullroad':(road.group(1)+'-'+road.group(2).strip() if road else ''),
                  'ping':float(ping.group(1)) if ping else None,
                  'rent':int(rent.group(1).replace(',','')),
                  'lay':lay.group(0) if lay else '',
                  'txt':t[:180]}
    return out

for name,sid in DISTRICTS:
    d=pool.setdefault(name,{})
    for pg in range(1,21):
        try: h=fetch(f'https://rent.591.com.tw/list?region=17&section={sid}&page={pg}')
        except Exception as e:
            print(name,pg,'ERR',str(e)[:60],flush=True); break
        cards=parse(h)
        new=sum(1 for c in cards if c not in d)
        d.update({k:v for k,v in cards.items() if k not in d})
        json.dump(pool,open(P,'w'),ensure_ascii=False)
        if new==0: break
        time.sleep(1.3)
    print(name,len(d),flush=True)
    time.sleep(1.3)
print('DONE total',sum(len(v) for v in pool.values()))
