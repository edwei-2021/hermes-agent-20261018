# 任務5A-4 ②591出租：rent_live_pool(11-20/21 全中山) → 300m 圈，完整列
import json, math
CLAT, CLNG = 25.0517485, 121.5433763
D = '/home/kevin/Task5/data/t5a4/'
def dist(lat, lng): return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)
out = []
for ln in open('/home/kevin/Task5/data/t5a1120/rent_live_pool.jsonl', encoding='utf-8'):
    d = json.loads(ln)
    if d.get('sec') != '中山區' or not d.get('lat'): continue
    dd = dist(d['lat'], d['lng'])
    if dd <= 300:
        out.append({'id': d['id'], '距離m': round(dd), '型態': d.get('kind'), '樣式': d.get('shape'),
                    '月租': d.get('rent'), '坪': d.get('ping'), '格局': d.get('layout'),
                    '地址': d.get('addr'), '刊登天': d.get('age_days'),
                    'url': f"https://rent.591.com.tw/rent-detail-{d['id']}.html"})
out.sort(key=lambda x: x['距離m'])
json.dump(out, open(D + 'rent591_300m.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('591出租 300m', len(out))
for x in out[:8]: print(x['距離m'], x['型態'], x['月租'], x['地址'])
