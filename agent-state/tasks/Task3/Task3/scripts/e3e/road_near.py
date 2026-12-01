# 任務3E：為 sel_land/sel_house 逐件標註鄰接道路（門牌庫最近門牌反查）＋分級
import json, os, sys, math, sqlite3
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DB
B = os.path.expanduser('~/Task3/data/e3e')
con = sqlite3.connect(DB)

def road_near(lat, lng):
    dlat, dlng = 0.0008, 0.0008
    rows = con.execute('SELECT road,e,n FROM door WHERE e BETWEEN ? AND ? AND n BETWEEN ? AND ?',
                       (lng - dlng, lng + dlng, lat - dlat, lat + dlat)).fetchall()
    best, bd = '', 9e9
    for road, e, n in rows:
        d = (e - lng) ** 2 * math.cos(math.radians(lat)) ** 2 + (n - lat) ** 2
        if d < bd:
            bd, best = d, road or ''
    # road_key 形如「路段」拆出可讀名
    name = best.replace('_D', '段').replace('_', '') if best else ''
    return name, round(math.sqrt(bd) * 111.0, 1)  # km→m

MAIN = ('自強一路', '自強二路', '光遠路', '鳳頂路', '文衡路', '鳳林路', '鳳松路', '勝利路', '三民路',
        '五福路', '福興', '林園路', '建國路', '協和路', '過埤路', '漢民路', '五甲路', '南京路',
        '八德路', '六和路', '新甲路', '福誠路', '中山三路', '中山四路', '霞海路', '光復路',
        '成功路', '育樂路', '育仁路', '復興路', '二聖路', '寧靜路', '康樂路', '平等路',
        '凱旋四路', '凱旋五路', '中華五路', '立信路', '仁愛路', '林森路', '光明路', '自由路',
        '衛武營', '經武路', '興邦路', '桂林路', '金馬路', '金福路', '瑞隆路', '公正路', '正修路')
def grade(road, distm):
    r = road or ''
    if any(m in r for m in MAIN):
        return '主要道路' if distm <= 60 else '臨主要道路側巷'
    if '巷' in r or '弄' in r:
        return '巷弄'
    if '路' in r or '街' in r or '道' in r:
        return '次要道路' if distm <= 40 else '巷弄'
    return '巷弄(內側)'

for fn in ('sel_land.json', 'sel_house.json'):
    items = json.load(open(B + '/' + fn))
    for x in items:
        rd, dm = road_near(x['lat'], x['lng'])
        x['near_road'] = rd
        x['road_m'] = dm
        x['grade'] = grade(rd, dm)
    json.dump(items, open(B + '/' + fn, 'w'), ensure_ascii=False)
    from collections import Counter
    print(fn, len(items), Counter(x['grade'] for x in items).most_common())
