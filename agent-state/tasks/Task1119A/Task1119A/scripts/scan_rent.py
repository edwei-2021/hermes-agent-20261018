# 1119A rent.591 新竹縣全量（SSR，連結格式 rent.591.com.tw/{id}）
import requests, re, json, time, os
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
s=requests.Session(); s.headers.update({'User-Agent':UA,'Accept-Language':'zh-TW,zh;q=0.9'})
s.get('https://rent.591.com.tw/', timeout=25)
OUT=os.path.expanduser('~/Task1119A/data/hsx_rent_raw.jsonl')
CARD=re.compile(r'href="(https://rent\.591\.com\.tw/(\d{8}))"[^>]*title="([^"]*)"')
seen=set(); f=open(OUT,'a',buffering=1)
if os.path.exists(OUT):
    for ln in open(OUT):
        try: seen.add(json.loads(ln)['id'])
        except: pass
pg=1; empty=0
while pg<=400 and empty<3:
    url=f'https://rent.591.com.tw/list?region=5&section=0&type=0&kind=0&page={pg}'
    try:
        r=s.get(url, timeout=30); t=r.text
        hits=[(m.start(), m.group(2), m.group(3)) for m in CARD.finditer(t)]
    except Exception as e:
        print('ERR',pg,str(e)[:60],flush=True); time.sleep(4); empty+=1; continue
    if not hits: empty+=1; print('pg',pg,'rows 0',flush=True); pg+=1; time.sleep(1); continue
    empty=0; new=0
    for i,(pos,hid,title) in enumerate(hits):
        w=t[pos:hits[i+1][0] if i+1<len(hits) else len(t)]
        mq=re.search(r'class="text-price"[^>]*>(.*?)</span>', w, re.S)
        price=re.sub(r'<[^>]+>','',mq.group(1)).strip().replace('\n','').replace(' ','') if mq else ''
        addr=''
        for pat in (r'width:170px[^>]*>([^<]+)<', r'class="f-text-span">([^<]*)</span>', r'c-blue[^>]*>([^<]*鄉[^<]*)<'):
            ma=re.search(pat,w)
            if ma: addr=ma.group(1).strip(); break
        if not addr:
            ma=re.search(r'(新竹縣[\u4e00-\u9fa5]{1,3}(?:鄉|鎮|市)[^<"]{0,30})', w)
            if ma: addr=ma.group(1).strip()
        info=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ', ' '.join(re.findall(r'<li>(.*?)</li>', w, re.S)))).strip()
        if hid in seen: continue
        seen.add(hid); new+=1
        f.write(json.dumps({'id':hid,'title':title,'price':price,'addr':addr,'info':info[:200]},ensure_ascii=False)+'\n')
    print('pg',pg,'rows',len(hits),'new',new,flush=True)
    pg+=1; time.sleep(0.6)
f.close()
print('SCAN_RENT_DONE', sum(1 for _ in open(OUT)), flush=True)
