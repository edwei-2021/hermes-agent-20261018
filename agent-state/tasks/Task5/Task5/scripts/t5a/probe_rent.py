# 探 check_rent / get_comparable_transactions 回傳結構：取單筆租賃案例欄位
import json, subprocess
MCP = 'https://toestate.tw/mcp'

def call(name, args, tag):
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                          'params': {'name': name, 'arguments': args}}, ensure_ascii=False)
    out = f'/home/kevin/Task5/data/t5a/_probe_{tag}.json'
    subprocess.run(['curl', '-sS', '-H', 'Content-Type: application/json',
                    '-H', 'Accept: application/json, text/event-stream',
                    '--data-binary', '@-', MCP, '-o', out],
                   input=payload.encode(), timeout=90, capture_output=True)
    for ln in open(out, encoding='utf-8'):
        if ln.startswith('data:'):
            d = json.loads(ln[5:])
            return json.loads(d['result']['content'][0]['text'])

j = call('check_rent', {'address': '台北市中山區林森北路383巷', 'county': '台北市', 'town': '中山區',
                        'rent_type': '整層住家', 'area_ping': 13.05}, 'rent')
print('keys:', list(j.keys()))
for k, v in j.items():
    if isinstance(v, list) and v:
        print(f'{k}: list[{len(v)}] 第一筆:', json.dumps(v[0], ensure_ascii=False)[:400])
print('subject:', json.dumps(j.get('subject'), ensure_ascii=False)[:200])
