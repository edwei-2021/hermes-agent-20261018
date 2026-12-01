# 1119A land.591 新竹縣全量（SSR 卡片正典），之後篩寶山
import requests, re, json, time, os
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
s=requests.Session(); s.headers.update({'User-Agent':UA})
s.get('https://land.591.com.tw/', timeout=25)
OUT=os.path.expanduser('~/Task1119A/data/hsx_land_raw.jsonl')
TITLE_RE=re.compile(r'<a class="link v-middle" href="https://land\.591\.com\.tw/sale/(\d+)"[^>]*title="([^"]*)"')
seen=set()
if os.path.exists(OUT):
    for ln in open(OUT):
        try: seen.add(json.loads(ln)['id'])
        except: pass
f=open(OUT,'a',buffering=1)
pg=1; empty=0
while pg<=200 and empty<3:
    try:
        r=s.get(f'https://land.591.com.tw/list?region=5&kind=0&type=2&page={pg}', timeout=30)
        html=r.text
    except Exception as e:
        print('ERR',pg,str(e)[:60],flush=True); time.sleep(4); empty+=1; continue
    hits=[(m.start(),m.group(1),m.group(2)) for m in TITLE_RE.finditer(html)]
    if not hits:
        empty+=1; print('pg',pg,'rows0',flush=True); pg+=1; time.sleep(1.5); continue
    empty=0
    for i,(pos,hid,title) in enumerate(hits):
        w=html[pos:hits[i+1][0] if i+1<len(hits) else len(html)]
        m=re.search(r'([\d,\.]+)坪', w)
        ping=float(m.group(1).replace(',','')) if m else None
        lines=re.findall(r'<span class="line"[^>]*>([^<]{1,10})</span>', w)
        ltype=lines[0] if lines else ''
        urban=next((x for x in lines if '都市土地' in x or '非都市' in x), '')
        mp=re.search(r'house-place.*?inline-flex-row"[^>]*>([^<]+)<', w, re.S)
        loc=mp.group(1).strip() if mp else ''
        mq=re.search(r'text-26px.*?inline-flex-row"[^>]*>([\d,\.]+)<', w, re.S)
        price=float(mq.group(1).replace(',','')) if mq else None
        if hid in seen: continue
        seen.add(hid)
        f.write(json.dumps({'id':hid,'title':title,'price':price,'ping':ping,'ltype':ltype,'urban':urban,'loc':loc,'url':f'https://land.591.com.tw/sale/{hid}'},ensure_ascii=False)+'\n')
    print('pg',pg,'rows',len(hits),flush=True)
    pg+=1; time.sleep(0.7)
f.close()
print('SCAN_LAND_DONE', sum(1 for _ in open(OUT)), flush=True)
