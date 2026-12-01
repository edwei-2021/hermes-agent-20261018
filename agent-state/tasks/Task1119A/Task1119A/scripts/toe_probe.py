import requests, json, os, sys
U='https://toestate.tw/mcp'
H={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
SID={}
def rpc(m, p=None, id=1):
    r=requests.post(U,headers={**H,**SID},json={'jsonrpc':'2.0','id':id,'method':m,'params':p or {}},timeout=60)
    sid=r.headers.get('mcp-session-id')
    if sid: SID['Mcp-Session-Id']=sid
    t=r.text
    i,j=t.find('{'), t.rfind('}')
    try: return json.loads(t[i:j+1]) if i>=0 else {'raw':t[:200]}
    except Exception as e: return {'parse_err':str(e),'head':t[:400]}
print('init', str(rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'h','version':'1'}}))[:160])
rpc('notifications/initialized')
tl=rpc('tools/list')
tools=tl.get('result',{}).get('tools',[])
print([t['name'] for t in tools])
for t in tools:
    print('##', t['name'], json.dumps(t.get('inputSchema',{}),ensure_ascii=False)[:400])
