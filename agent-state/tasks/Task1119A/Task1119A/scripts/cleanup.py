import psutil, os, json
me=os.getpid()
killed=[]
for p in psutil.process_iter(['pid','cmdline']):
    try:
        pid=p.info['pid']
        if pid==me: continue
        c=p.info['cmdline'] or []
        if len(c)>=2 and c[0].endswith('python3') and c[1].endswith('scan_sale.py'):
            p.terminate(); killed.append(pid)
    except Exception: pass
print('killed', killed)
import collections
D=os.path.expanduser('~/Task1119A/data')
lines=[json.loads(l) for l in open(D+'/hsx_sale.jsonl')]
uniq={}
for r in lines: uniq[r['houseid']]=r
print('before', len(lines), 'after', len(uniq))
if len(lines)!=len(uniq):
    open(D+'/hsx_sale.jsonl','w').write('\n'.join(json.dumps(r,ensure_ascii=False) for r in uniq.values())+'\n')
