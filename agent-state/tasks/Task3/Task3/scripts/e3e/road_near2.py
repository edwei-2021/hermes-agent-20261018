# 任務3E v2：道路分級——DoorDB road 級取主要道路序列點 → 物件到道路折線距離；
# 建物另以地址路名/巷名直接分級。
import json, os, sys, math, re
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB
B = os.path.expanduser('~/Task3/data/e3e')
db = DoorDB()

MAIN_ROADS = {
 '鳳山區': ['自強一路','自強二路','光遠路','光遠路南段','鳳頂路','文衡路','文芳路','鳳林路','鳳松路',
          '勝利路','三民路','五福路','福興西路','林園路','建國路(鳳山)','協和路','過埤路','漢民路',
          '五甲路','南京路','八德路','六和路','新甲路','福誠路','林森路','光明路','自由路','光明路',
          '中山東路','中山西路','大智路','甲頂路','忠孝路','仁愛路','誠峰路','東山東路','河濱路'],
 '前鎮區': ['中山三路','中山四路','霞海路','光復路','成功路','育樂路','育仁路','復興路','復興二路',
          '二聖路','寧靜路','康樂路','平等路','凱旋四路','凱旋五路','中華五路','立信路','仁愛三路',
          '林森四路','瑞隆路','公正路','正修路','前鎮路','興國路','興邦路','桂林路','金馬路','金福路',
          '賢明新路','賢誠街'],
}
def geo_road(dist, road, hao):
    try:
        g = db.geo(f'高雄市{dist}{road}{hao}號')
        return (g[0], g[1]) if g else None
    except Exception:
        return None

ROAD_PTS = {}
for dist, roads in MAIN_ROADS.items():
    for rd in set(roads):
        pts = [p for p in (geo_road(dist, rd, h) for h in ('1', '30', '60', '100', '150', '200', '260')) if p]
        if pts:
            ROAD_PTS[(dist, rd)] = pts
print('主要道路點庫', len(ROAD_PTS))

def pt_seg_m(p, a, b):
    # 近似：度→公尺
    k = 111000.0
    px, py = p[1] * k * math.cos(math.radians(p[0])), p[0] * k
    ax, ay = a[1] * k * math.cos(math.radians(p[0])), a[0] * k
    bx, by = b[1] * k * math.cos(math.radians(p[0])), b[0] * k
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def road_dist(dist, lat, lng):
    best = ('', 9e9)
    for (d, rd), pts in ROAD_PTS.items():
        if dist and d != dist:
            continue
        p = (lat, lng)
        dm = min((pt_seg_m(p, pts[i], pts[min(i + 1, len(pts) - 1)]) for i in range(len(pts))), default=9e9)
        if len(pts) == 1:
            dm = pt_seg_m(p, pts[0], pts[0])
        if dm < best[1]:
            best = (rd, dm)
    return best[0], round(best[1])

def addr_grade(addr, dist_name):
    a = (addr or '').replace(' ', '')
    m = re.search(r'([\u4e00-\u9fff0-9]+(?:路|街|道|大道))([\d]+巷)?', a)
    if not m:
        return None, None
    road, xiang = m.group(1), m.group(2)
    base = re.sub(r'[南西北東南]{0,2}(路|街|道)$', '', road) + road[-1]
    main = any(r in road or road in r for (d, r) in ROAD_PTS)
    if xiang:
        xn = int(xiang.replace('巷', ''))
        return f'{road}{xiang}', ('主要道路之大型巷(巷號%d)' % xn if main and xn >= 100 else
                                  '主要道路側巷(巷號%d)' % xn if main else
                                  '一般巷道(巷號%d)' % xn)
    if main:
        return road, '主要道路(臨路)'
    return road, '次要道路'

for fn in ('sel_land.json', 'sel_house.json'):
    items = json.load(open(B + '/' + fn))
    for x in items:
        g = x.get('town') or ''
        rd, dm = road_dist(g, x['lat'], x['lng'])
        x['main_road'] = rd
        x['main_road_m'] = dm
        agr, agrade = addr_grade(x.get('addr') or '', g)
        x['addr_road'] = agr or ''
        if agrade:
            x['grade'] = agrade
        else:
            x['grade'] = ('臨主要道路(≈%dm)' % dm) if dm <= 100 else ('近主要道路(≈%dm)' % dm) if dm <= 300 else '巷弄內側(最近主要道路≈%dm)' % dm
    json.dump(items, open(B + '/' + fn, 'w'), ensure_ascii=False)
    from collections import Counter
    print(fn, len(items), Counter(x['grade'] for x in items).most_common(6))
json.dump({f'{d}|{r}': p for (d, r), p in ROAD_PTS.items()}, open(B + '/main_road_pts.json', 'w'), ensure_ascii=False)
print('saved road pts')
