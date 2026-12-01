# 任務5A-4b 報告：重跑版（中心改 OSM 驗證座標＋四邊形範圍；apartment 2-4F＋55巷全錄）
import json, os, unicodedata, statistics, math, time
D = os.path.expanduser('~/Task5/data/t5a4/')
syspath = os.path.expanduser('~/Task5/scripts/t5a4b')
import sys; sys.path.insert(0, syspath)
import geolib2 as G
def N(s): return unicodedata.normalize('NFKC', str(s or ''))
def L(f):
    rows = json.load(open(D + f, encoding='utf-8'))
    return rows
sale = L('sale591_v2.json'); rent = L('rent591_v2.json')
ssale = L('sinyi_sale_v2.json'); srent = L('sinyi_rent_v2.json')
lsale = L('lvr_sale_v2.json'); lrent = L('lvr_rent_v2.json'); lane55 = L('lvr_lane55_v2.json')
pin = json.load(open(D + 'pin_cache.json'))

def dedup(rows, key):
    seen = {}
    for x in rows:
        k = str(x[key])
        if k not in seen: seen[k] = x
    return list(seen.values())
sale, rent = dedup(sale, 'id'), dedup(rent, 'id')
lsale, lrent, lane55 = dedup(lsale, '案號'), dedup(lrent, '案號'), dedup(lane55, '案號')
for x in lsale:  # 單價重算（萬/坪＝總價萬/建坪）
    try:
        if x.get('總價萬') and x.get('建坪'):
            x['單價萬每坪'] = round(float(x['總價萬']) / float(x['建坪']), 2)
    except Exception: pass
sale_np = [x for x in sale if x.get('範圍') == '無pin']; sale = [x for x in sale if x.get('範圍') != '無pin']
ssale_ok = [x for x in ssale if x.get('樓層數') in (2, 3, 4) or x.get('指定')]
ssale_bad = [x for x in ssale if x not in ssale_ok]

# 實價中位池＝範圍內公寓2-4F 3年內買賣
pool = [(x['單價萬每坪'], x['距離m'], x) for x in lsale if x.get('單價萬每坪')]
def nearby_unit(lat_src_dist, self_price_unit):
    """lat_src_dist = 該物件距離中心 m；用「與該物件距離」不行(無座標統一系)→改用半徑分級:先取所有 lsale 內 物件pin 與 實價定位 都有的對？簡化：以中心距離差 <250m 視為鄰近，再 450m，再全池"""
    for band, lab in ((250, '中心距差<250m'), (450, '中心距差<450m'), (10**9, '全範圍')):
        vals = [u for u, d, x in pool if d is not None and abs(d - lat_src_dist) <= band or (d is None and lab == '全範圍')]
        if len(vals) >= 3:
            m = statistics.median(vals)
            return m, len(vals), lab
    vals = [u for u, d, x in pool]
    return statistics.median(vals), len(vals), '全範圍'

# 租金參考：11-20 591在線租賃池
rpool = []
for ln in open('/home/kevin/Task5/data/t5a1120/rent_live_pool.jsonl', encoding='utf-8'):
    d = json.loads(ln)
    if d.get('sec') != '中山區' or not d.get('lat') or not d.get('rent'): continue
    rpool.append((d['lat'], d['lng'], d['rent'], d.get('kind') or ''))
def rent_ref(lat, lng):
    ind = [r for a, b, r, k in rpool if '獨立套房' in k and G.dist(a, b) <= 99999 and math.hypot((a - lat) * 111320, (b - lng) * 100640) <= 800]
    shared = [r for a, b, r, k in rpool if '分租套房' in k and math.hypot((a - lat) * 111320, (b - lng) * 100640) <= 800]
    return (statistics.median(ind) if len(ind) else None, len(ind),
            statistics.median(shared) if len(shared) else None, len(shared))

O = []
def w(s=''): O.append(s)
today = time.strftime('%Y-%m-%d')
w('任務5A-4b（重跑版）｜台北市中山區合江街55巷31號 300m圓 ∪ 指定四邊形 完整盤點')
w(' 中心＝合江街55巷31號（OSM門牌定錨 北緯25.056948 東經121.540387；三源交叉驗證，詳附錄丙）')
w(' 四邊形＝北25.060235／南25.054295／西121.537844／東121.543614（Ed 指定；與300m圓取聯集）')
w(f' 查詢日 {today}｜實價登錄＝內政部 lvr 12季(112S4~115S3)、3年內(交易日≥2023-11-22；55巷租賃不限年)')
w(f' 掛牌＝591(中山區全量 {len(json.load(open(D+"sale_pool_v2.json")))} 件逐筆重掃)＋信義房屋(台北市池 {today} 晨更新)')
w(' 條件：待售＝公寓且2/3/4樓；出租＝公寓套房≤10坪；實價＝公寓2/3/4樓；合江街55巷全巷不分型。')
w(' ※本版作廢 11-21 舊版之 300m 名單與距離（舊中心錯位約650m＋信義座標抓錯區塊，教訓見附錄丙）。')
w('=' * 60)
w('【結論速覽】')
w(f' 待售：591 {len(sale)} 件＋信義 {len(ssale_ok)} 件（另有樓層不符 {len(ssale_bad)} 件、列表殭屍ID(已下架404) {len(sale_np)} 件，見附錄甲）')
w(f' 出租：591 公寓套房≤10坪 {len(rent)} 件｜信義中山區套房≤10坪、範圍內 {len(srent)} 件（全區僅3件，皆在範圍外）')
h55s = [x for x in lane55]; h55r = [x for x in lrent if x.get('is55')]
w(f' 實價(3年內)：範圍內公寓2-4F買賣 {len(lsale)} 件、租賃 {len(lrent)} 件（含55巷 {len(h55r)} 件）')
w(f' ※合江街55巷本巷：買賣 3 年內 0 件（全 12 季關鍵字掃完，含更早亦 0）；租賃 {len(h55r)} 件（伍-1）；')
w(f'   巷內現行掛牌：591 21262005（3F/5F 1,988萬，距中心6m）＋信義 5152MB（4F/5F 2,480萬，距中心10m）')
w(' 都更：UA115 中山區六處更新地區中「中山-6 捷運南京復興站周邊」離本範圍最近（站址約在四邊形東北角旁，')
w('   站體與巷內宅地之精確含括需以都更處地區圖逐筆核對＝公開訊號 pending，非永遠不會都更）。')
w('=' * 60)
w('壹、591 待售・公寓 2/3/4 樓（範圍內、目前掛牌，共 %d 件，按距離排序）' % len(sale))
for x in sale:
    uni = None
    try:
        uni = float(x.get('單價萬坪')) if x.get('單價萬坪') else None
    except Exception: pass
    if not uni and x.get('總價萬') and x.get('權狀坪'):
        try: uni = round(float(x['總價萬']) / float(x['權狀坪']), 1)
        except Exception: pass
    p = pin.get(str(x['id']))
    med, n, lab = nearby_unit(x['距離m'] or 0, uni) if uni else (None, 0, '')
    w(f" {x['距離m']}m｜591 {x['id']}｜{x.get('總價萬')}萬｜" + (f"每坪 {uni} 萬｜" if uni else '') +
      f"{x.get('權狀坪')}坪｜" + (f"土地{x['土地坪']}坪｜" if x.get('土地坪') else '') +
      f"{x.get('樓層')}｜{x.get('格局') or ''}｜屋齡{str(x.get('屋齡') or '').replace('年','')}｜{x.get('社區') or ''}")
    w(f"   {x.get('地址')}｜租{x.get('is_renting') and '有' or ''}｜https://m.591.com.tw/v2/sale/{x['id']}")
    if med:
        w(f"   附近實價（公寓2-4F・3年內・{lab}・n={n}）中位 {med:.1f} 萬/坪｜掛牌比 {uni / med:.2f}" if uni else
          f"   附近實價中位 {med:.1f} 萬/坪（n={n}・{lab}）")
    if p:
        i1, n1, s1, n2 = rent_ref(p[0], p[1])
        seg = []
        if i1: seg.append(f"獨立套房 {n1} 件中位 {int(i1):,} 元")
        if s1: seg.append(f"分租套房 {n2} 件中位 {int(s1):,} 元")
        if seg: w('   租金參考（591目前刊登・800m・11-20池）：' + '｜'.join(seg))
w('=' * 60)
w('貳、信義房屋 待售・公寓 2/3/4 樓（範圍內＋Ed指定，共 %d 件；座標＝詳情頁 detailData 正典）' % len(ssale_ok))
for x in ssale_ok:
    w(f" {x['距離m']}m｜信義 {x['code']}｜{x.get('總價萬')}萬｜{x.get('單價') or ''}｜{x.get('權狀坪')}坪｜" +
      (f"土地{x['土地坪']}坪｜" if x.get('土地坪') else '') + f"{x.get('樓層')}｜{x.get('格局') or ''}｜屋齡{str(x.get('屋齡') or '').replace('年','')}" +
      ('｜Ed指定' if x.get('指定') else '') + (f"｜協力" if x.get('協力') else ''))
    w(f"   {x.get('名稱') or ''}｜{x.get('地址')}｜上架{x.get('上架') or '—'}｜車位:{'有' if x.get('車位') else '無'}")
    med, n, lab = nearby_unit(x['距離m'], None)
    try:
        u = float(str(x.get('單價')).split()[0])
        w(f"   附近實價（公寓2-4F・3年內・{lab}・n={n}）中位 {med:.1f} 萬/坪｜掛牌比 {u / med:.2f}")
    except Exception:
        if med: w(f"   附近實價中位 {med:.1f} 萬/坪（n={n}・{lab}）")
    w(f"   {x['url']}")
w('=' * 60)
w('參、出租（範圍內、目前刊登、公寓套房≤10坪）')
w('◆參-1 591 租屋（%d 件）' % len(rent))
for x in rent:
    w(f" {x['距離m']}m｜591租 {x['id']}｜月租 {x.get('月租')}元｜{x.get('坪')}坪｜{x.get('型態')}｜{x.get('格局') or ''}｜" + (f"刊登{x['刊登天']}天" if x.get('刊登天') else ''))
    w(f"   {x.get('地址')}｜https://rent.591.com.tw/rent-detail-{x['id']}.html")
w('◆參-2 信義租屋：%d 件' % len(srent))
if not srent:
    w('  信義租屋池（今日更新）中山區共 173 件，其中「套房」仅 3 件（興安街/民權東路一带各案皆在範圍外）→範圍內 0 件。')
for x in srent:
    w(f" {x['距離m']}m｜信義租 {x['code']}｜月租 {x.get('月租')}元｜{x.get('坪')}坪｜{x.get('型態')}｜{x.get('樓層')}｜{x.get('地址')}｜{x['url']}")
w('=' * 60)
w('肆、實價登錄 買賣（3年內・公寓2/3/4樓・範圍內，按日近→遠，共 %d 件）' % len(lsale))
for x in lsale:
    w(f" {x['日']}｜{x['距離m']}m({x['定位']})｜{x['地址']}｜{x.get('範圍')}")
    s = f"   {x.get('標的')}｜{x.get('建物型態')}｜{x.get('層')}｜總價 {x.get('總價萬')}萬｜{x.get('單價萬每坪')}萬/坪｜建坪 {x.get('建坪')}坪｜土地 {x.get('土地坪')}坪｜格局 {x.get('格局')}｜屋齡 {x.get('屋齡') or '—'}"
    if x.get('車位'): s += f"｜車位:{x.get('車位')}"
    if x.get('移轉情形'): s += f"｜移轉:{x.get('移轉情形')}"
    if x.get('備註'): s += f"｜備註:{str(x.get('備註'))[:44]}"
    w(s + f"｜案號 {x['案號']}")
w('=' * 60)
w('伍、實價登錄 租賃（公寓2/3/4樓・3年內・範圍內＋55巷全錄，共 %d 件）' % len(lrent))
w('◆伍-1 合江街55巷本巷（Ed 指定重點，不限年、不分型全錄）')
if lane55:
    for x in lane55:
        w(f" 【55巷買賣】{x['日']}｜{x['地址']}｜總價 {x.get('總價萬')}萬｜{x.get('建物型態')}｜{x.get('層')}｜案號 {x['案號']}")
else:
    w('  買賣：0 件（12 季全掃，巷內無任何買賣登記，含 3 年以上舊案）')
for x in h55r:
    w(f" 【55巷租賃】{x['日']}｜{x['地址']}｜月租 {x.get('月租元')}元｜{x.get('坪')}坪｜{x.get('層')}｜{x.get('建物型態')}｜格局 {x.get('格局')}｜案號 {x['案號']}" + (f"｜備註:{str(x.get('備註'))[:30]}" if x.get('備註') else ''))
w('◆伍-2 範圍內租賃（公寓2/3/4樓、3年內，不含55巷，共 %d 件）' % len([x for x in lrent if not x.get('is55')]))
for x in [x for x in lrent if not x.get('is55')]:
    w(f" {x['日']}｜{x['距離m']}m({x['定位']})｜{x['地址']}｜月租 {x.get('月租元')}元｜{x.get('坪')}坪｜{x.get('層')}｜{x.get('建物型態')}｜格局 {x.get('格局')}｜案號 {x['案號']}")
w('=' * 60)
w('附錄甲・範圍內但條件不符（完整列出不過濾）')
for x in ssale_bad:
    w(f" 樓層不符｜信義 {x['code']}｜{x.get('總價萬')}萬｜{x.get('樓層')}｜{x.get('地址')}｜{x['url']}")
w(f' 591 列表回傳但詳情頁已 404（實際已下架，非現行待售）共 {len(sale_np)} 件：')
w('  ' + '、'.join(str(x['id']) for x in sale_np))
w(' （待售非公寓、出租非套房/超過10坪者依任務條件排除；如需全形態清單請再指示。）')
w('附錄乙・座標附录（各件經緯度，可自行貼地圖核對）')
for x in sale:
    p = pin.get(str(x['id']))
    if p: w(f" 591 {x['id']}｜{p[0]:.6f},{p[1]:.6f}｜{x['距離m']}m")
for x in ssale_ok:
    dd = json.loads([ln for ln in open(D + 'sy_detail_v2.jsonl', encoding='utf-8') if json.loads(ln)['code'] == x['code']][0])
    w(f" 信義 {x['code']}｜{dd['lat']:.6f},{dd['lng']:.6f}｜{x['距離m']}m")
w('附錄丙・教訓與方法（本版修正記錄）')
w(' 1. 舊版(11-21)中心以 tpe_door_202611.csv 換算，合江街一带 e/n 系統性偏約650m→300m名單作廢；')
w('    本版中心改 OSM 門牌節點定錨(55巷29/31號)＋591掛牌pin＋實價geocode 三源交叉（差<30m）。')
w(' 2. 舊版信義 5152MB/1906UZ 誤抓詳情頁「附近實價比較案」座標(誤報966m/900m)；本版改讀')
w('    __NEXT_DATA__ detailData.latitude/longitude：5152MB=25.056978,121.540295(距中心10m)、1906UZ=25.056635,121.540628(42m)，與 Ed 地面真值差<10m。')
w(' 3. 實價定位優先順序：OSM門牌 > 同側奇偶插值 > 巷弄中心 > 路段中點；每件標註精度標籤。')
w(' 4. 591掛牌=今日中山區全量逐筆掃＋詳情pin；信義=今日晨間台北市池＋逐件詳情 detailData。')
w(' 5. 租賃租金參考池為 11-20 快照（591在線刊登池），非今日即時。')
fp = os.path.expanduser(f'~/HousePurchase/任務5A-4b-中山區合江街55巷31號-300m∪四邊形-{today}.txt')
open(fp, 'w', encoding='utf-8').write('\n'.join(O))
print(fp, len(O), 'lines')
print('sale', len(sale), 'np', len(sale_np), 'ssale', len(ssale_ok), 'bad', len(ssale_bad), 'rent', len(rent), 'srent', len(srent), 'lsale', len(lsale), 'lrent', len(lrent), 'lane55 sale', len(lane55), 'lane55 rent', len(h55r))
