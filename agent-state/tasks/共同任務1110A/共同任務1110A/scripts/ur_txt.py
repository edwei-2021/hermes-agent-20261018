# R12 列管 + R04 審議 PDF 文字擷取 → JSONL（hermes toolchain python 執行）
import os,json,sys,re,glob
from pypdf import PdfReader
def txt_of(fp,limit=12000):
    try:
        r=PdfReader(fp)
        t=''.join((p.extract_text() or '') for p in r.pages[:40])
        return re.sub(r'\s+',' ',t)[:limit]
    except Exception as e:
        return None
which=sys.argv[1]
outp={'r12':'/home/kevin/共同任務1110A/data/r12_text.jsonl',
      'r04':'/home/kevin/共同任務1110A/data/r04_text.jsonl'}[which]
srcp={'r12':'/mnt/d/h-data/ur-pool/R12/files/*',
      'r04':'/mnt/d/h-data/ur-pool/R04/files/*'}[which]
files=[f for f in glob.glob(srcp) if f.lower().endswith('.pdf')]
done=set()
if os.path.exists(outp):
    for l in open(outp,encoding='utf-8'):
        try: done.add(json.loads(l)['file'])
        except Exception: pass
n=0
with open(outp,'a',encoding='utf-8') as w:
    for fp in files:
        if fp in done: continue
        t=txt_of(fp)
        w.write(json.dumps({'file':fp,'text':t},ensure_ascii=False)+'\n'); n+=1
        if n%50==0: print(which,n,'/',len(files),flush=True)
print(which,'DONE new:',n,'total pdfs:',len(files))
