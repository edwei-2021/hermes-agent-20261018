# 同實體pin座標比對＋剔除原因追溯
import json, os, requests

B = os.path.expanduser('~/Task5B/data/t5b')
sel = {str(y['id']): y for y in json.load(open(B + '/sel5b.json'))}
excl = json.load(open(B + '/excl5b.json'))
E = {str(e['id']): e for e in excl}
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

groups = [
    ('20935964(報告件)', ['20935964', '25132474']),
    ('20936483(報告件)', ['20936483', '21090842', '21182369']),
    ('20907550/21050262(報告內兩件?)', ['20907550', '21050262', '20992141']),
    ('20743002/21209003(40巷27.91坪)', ['20743002', '21209003']),
    ('21207819/21207831(50巷24.07坪)', ['21207819', '21207831']),
    ('20949751/21074170/20953458(60巷24.17電梯)', ['20949751', '21074170', '20953458']),
    ('21002186/20942968(40巷35.92 2F)', ['21002186', '20942968']),
    ('20949835/21002202(16巷35.19)', ['20949835', '21002202']),
]
for label, ids in groups:
    print('\n===', label)
    for i in ids:
        st = '主清單' if i in sel else ('剔除:' + (E.get(i, {}).get('why') or E.get(i, {}).get('reason', '?'))[:34] if i in E else '未入選(未進候選/其他)')
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': i}, headers=H, timeout=15).json()
            w = j.get('ware') or {}
            print(f"  {i}: {st} | BFF price={w.get('price')} lat={w.get('latitude') or j.get('info',{}).get('latitude')} lng={w.get('longitude') or j.get('info',{}).get('longitude')} posttime={w.get('posttime')}")
        except Exception as ex:
            print(f'  {i}: {st} | BFF ERR {ex}')
