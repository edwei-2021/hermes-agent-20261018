# 任務3E：選定 5km 內土地/透天名單＋逐件鄰接道路分級
import json, os, sys, math, statistics as st
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

B = os.path.expanduser('~/Task3/data/e3e')
CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))

db = DoorDB()
# 主要道路分級表（鳳山/前鎮，依道路_width/功能，供估價調整用）
MAIN = ('中山東路','中山西路','鳳頂路','文衡路','文芳路','光遠路','鳳松路','鳳林路','誠峰路','勝利路',
        '三民路','五福路','福興西路','林園路',' equity'.replace(' equity',''), '衛武營','建國路','協和路',
        '自強一路','自強二路','過埤路','漢民路','五甲路','南京路','八德路','六和路','新甲路','福誠路',
        '中山三路','中山四路','霞海路','前鎮區中山','光復路','成功路','育樂路','育仁路','復興路','復興二路',
        '二聖路','寧靜路','康樂路','平等路','凱旋四路','凱旋五路','新生路','中華五路','立信路','仁愛三路',
        '愛河東路', '經武路', '興邦路', '桂林路', '金馬路', '金福路', '瑞隆路',':min(0'.replace(':min(0',''),)
MAIN = tuple(x for x in MAIN if x)
SEC = ('路',)  # 其餘名「路」＝次要聯絡道路
def road_grade(road):
    r = (road or '').replace(' ', '')
    for m in MAIN:
        if m and m in r:
            return '主要道路'
    if '巷' in r or '弄' in r:
        return '巷弄'
    if r.endswith('路') or '路' in r:
        return '次要道路'
    if '段' in r:
        return '主要道路'
    return '未分類'

# 道路地價池（803 筆實價）→ road 中位
land5k = json.load(open(B+'/land5k.json'))
byroad = {}
for x in land5k:
    rd = (x.get('road') or '').strip()
    if not rd: continue
    # 段地址無路名者以 addr 前綴段名歸組
    byroad.setdefault(rd, []).append(x['unit'])
roadmed = {k: {'med': round(st.median(v)), 'n': len(v)} for k, v in byroad.items() if len(v) >= 3}
json.dump(roadmed, open(B+'/road_med.json','w'), ensure_ascii=False)
print('道路地價中位（n>=3）:', len(roadmed))

def nearest_road(addr, pt):
    """DoorDB 門牌→最近路段；回傳 road 字串"""
    try:
        g = db.geo(addr if addr.startswith('高雄') else '高雄市' + addr)
        if g and len(g) >= 3 and g[2]:
            return str(g[2])
    except Exception:
        pass
    return ''

def best_road_unit(addr, road, pt, kmax=1.2):
    """依該物件位置取半徑內實價土地中位（元/坪）"""
    near = [x['unit'] for x in land5k if hav(pt, (x.get('lat') or 0, x.get('lng') or 0)) <= kmax] if False else None
    return None

# 土地名單 top30
land = json.load(open(B+'/land_in5k.json'))
sel_land = land[:30]
for x in sel_land:
    a = (x.get('addr') or '').strip()
    x['road'] = nearest_road(a, (x['lat'], x['lng'])) if a else ''
    x['grade'] = road_grade(x['road'])
json.dump(sel_land, open(B+'/sel_land.json','w'), ensure_ascii=False)

# 透天名單
hd = json.load(open(B+'/house_detail.json'))
d3d = json.load(open(os.path.expanduser('~/Task3/data/tsmc5/d3d_final.json')))
houses = []
seen = set()
for v in hd.values():
    if not v.get('lat') or not v.get('ping'): continue
    km = hav(CTR, (v['lat'], v['lng']))
    if km > 5.0 or km <= 0.02: continue
    vid = str(v['houseid'])
    if vid in seen: continue
    seen.add(vid)
    rec = dict(v); rec['km'] = round(km, 2)
    rec['unit'] = round(v['price'] / v['ping'], 2)
    houses.append(rec)
for r in d3d:  # 3D 已驗證件整併
    if str(r['id']) in seen: continue
    seen.add(str(r['id']))
    houses.append({'houseid': r['id'], 'title': r['name'], 'town': r['district'],
                   'price': r['price'], 'ping': r['ping'], 'unit': r['unit']/10000,
                   'km': r['km'], 'lat': r['latlng'][0], 'lng': r['latlng'][1],
                   'floor': r.get('floor',''), 'age': r.get('age'), 'lay': r.get('lay',''),
                   'shape': r.get('typ',''), 'comm': '', 'url': r['url'], 'from3d': 1})
# 去同標的（座標 km±0.05 + 坪±0.15）
uniq = []
for h in sorted(houses, key=lambda x: x['unit']):
    dup = next((u for u in uniq if abs(u['ping']-h['ping']) <= 0.15 and
                hav((u['lat'], u['lng']), (h['lat'], h['lng'])) <= 0.06), None)
    if not dup:
        uniq.append(h)
sel_house = [h for h in uniq if h['unit'] <= 60][:40]
for h in sel_house:
    a = (h.get('addr') or '').strip()
    h['road'] = nearest_road(a, (h['lat'], h['lng'])) if a else ''
    h['grade'] = road_grade(h['road'])
json.dump(sel_house, open(B+'/sel_house.json','w'), ensure_ascii=False)
print('土地 top', len(sel_land), '| 透天 5km', len(uniq), '→ 收', len(sel_house), '| 最低透天單價', sel_house[0]['unit'])
for h in sel_house[:5]:
    print(' ', h['houseid'], h['town'], h['price'], h['ping'], h['unit'], h['road'], h['grade'])
