#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 任務四：台北市捷運可達房屋掃描。逐區 section 分頁，增量狀態可續跑。
import time, json, re, os
S='/home/kevin/.hermes/cache/scratch/mrt/'
JL=S+'tpe_house_591.jsonl'
ST=S+'tpe_scan_state.json'
SECS=[('文山區',12),('松山區',4),('中正區',1),('信義區',7)]
MAXPAGES=9  # pages per call (stay under ~90s ws limit)
st=json.load(open(ST)) if os.path.exists(ST) else {}
SEEN=set()
if os.path.exists(JL):
    for l in open(JL):
        try: SEEN.add(json.loads(l)['url'])
        except Exception: pass

JS=r"""(()=>{
 const seen=new Set(); const out=[];
 document.querySelectorAll('a[href*="detail"]').forEach(a=>{
   let el=a,best=null;
   for(let i=0;i<6&&el;i++){el=el.parentElement;if(el&&/萬/.test(el.innerText||'')){best=el;break}}
   if(!best)return; const u=a.href.split('?')[0]; if(seen.has(u))return; seen.add(u);
   out.push(u+' @@ '+best.innerText.replace(/\n/g,'|'));
 });
 return JSON.stringify(out);
})()"""

def parse(url,t,dist):
    seg=[s.strip() for s in t.split('|')]
    m=re.search(r'([\d,]+)\|萬\|',t)
    if not m: return None
    price=int(m.group(1).replace(',',''))
    mp=re.search(r'權狀([\d.]+)坪',t)
    if not mp: return None
    ping=float(mp.group(1))
    mu=re.search(r'([\d.]+)萬/坪',t)
    unit=float(mu.group(1)) if mu else round(price/ping,2)
    ty=None
    for k in ('電梯大樓','住宅大樓','華廈','透天厝','公寓','套房','店鋪','廠辦'):
        if '|'+k+'|' in '|'+t: ty=k; break
    myr=re.search(r'\|(\d{1,2})年\|',t); yr=myr.group(1) if myr else ''
    fl=''
    for s in seg:
        if re.match(r'^(整棟|\d+F)/',s) or re.match(r'^\d{1,2}F/\d{1,2}F$',s): fl=s; break
    lay=''
    ml=re.search(r'(\d+房\d+廳\d+衛)',t)
    if ml: lay=ml.group(1)
    road=''
    for i,s in enumerate(seg):
        if s.startswith(dist+'-') or s==dist+'-':
            if i+1<len(seg) and re.match(r'^[\u3400-\u9fff]',seg[i+1]): road=seg[i+1]
            break
    return {'dist':dist,'price':price,'ping':ping,'unit':unit,'type':ty,'lay':lay,'yr':yr,
            'fl':fl,'road':road,'park':'含車位' in t,'url':url}

TABS=0
def nav(url):
    global TABS
    try:
        if TABS==0: new_tab(url); TABS=1
        else: goto_url(url)
        return True
    except Exception:
        try: ensure_real_tab(); new_tab(url); return True
        except Exception: return False

jl=open(JL,'a')
done_all=True
used=0
for d,sid in SECS:
    key=str(sid)
    pg=st.get(key,0)
    if pg<0: continue  # finished
    while used<MAXPAGES:
        done_all=False
        if not nav(f'https://sale.591.com.tw/?regionid=1&section={sid}&shType=list&firstRow={30*pg}'):
            break
        time.sleep(8)
        raw=js(JS)
        cards=json.loads(raw) if raw else []
        if not cards or len(cards)<10:
            time.sleep(8); raw=js(JS); c2=json.loads(raw) if raw else []
            if len(c2)>len(cards): cards=c2
        n=0
        for c in cards:
            u,_,t=c.partition(' @@ ')
            if u in SEEN: continue
            r=parse(u,t,d)
            if not r: continue
            SEEN.add(u); jl.write(json.dumps(r,ensure_ascii=False)+'\n'); n+=1
        jl.flush(); os.fsync(jl.fileno())
        used+=1
        print(d,'page',pg,'cards',len(cards),'new',n,flush=True)
        if len(cards)<10:
            sh=st.get(key+'_s',0)+1; st[key+'_s']=sh
            if sh>=3 or pg>=50: st[key]=-1
            json.dump(st,open(ST,'w'),ensure_ascii=False)
            break
        st[key+'_s']=0
        if pg>=50: st[key]=-1
        else: st[key]=pg+1
        json.dump(st,open(ST,'w'),ensure_ascii=False)
        pg=st.get(key,pg)
        if st.get(key,-2)==-1: break
        if used>=MAXPAGES: break
    if st.get(key,0)>=0: done_all=False
json.dump(st,open(ST,'w'),ensure_ascii=False)
jl.close()
print('ALL DONE' if done_all else f'PAUSED (pages used {used})')
