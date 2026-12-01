import requests, json, sys, re
U='https://toestate.tw/mcp'
H={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
SID={}
def rpc(m, p=None, id=1):
    r=requests.post(U,headers={**H,**SID},json={'jsonrpc':'2.0','id':id,'method':m,'params':p or {}},timeout=90)
    sid=r.headers.get('mcp-session-id')
    if sid: SID['Mcp-Session-Id']=sid
    try: t=r.content.decode('utf-8')
    except Exception: t=r.text
    i,j=t.find('{'), t.rfind('}')
    return json.loads(t[i:j+1]) if i>=0 else {'raw':t[:300]}
def call(tool, args):
    rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'h','version':'1'}})
    rpc('notifications/initialized')
    out=rpc('tools/call',{'name':tool,'arguments':args})
    c=out.get('result',{}).get('content') or []
    txt='\n'.join(x.get('text','') for x in c if x.get('type')=='text')
    if not txt: txt=json.dumps(out,ensure_ascii=False)[:1500]
    return txt
if __name__=='__main__':
    tool=sys.argv[1]; args=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
    print(call(tool,args)[:6000])
