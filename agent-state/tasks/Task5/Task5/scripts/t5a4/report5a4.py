# 任務5A-4 報告產出：純文字、完整列入、去重(案號/掛牌號)
import json, os, unicodedata
D = os.path.expanduser('~/Task5/data/t5a4/')
def N(s): return unicodedata.normalize('NFKC', str(s or ''))
def L(f):
    rows = json.load(open(D + f, encoding='utf-8'))
    for x in rows:
        if '地址' in x: x['地址'] = N(x['地址'])
    return rows
sale = L('sale591_300m.json'); rent = L('rent591_300m.json')
ssale = L('sinyi_sale_300m.json'); srent = L('sinyi_rent_cands.json')
lsale = L('lvr_sale.json'); lrent = L('lvr_rent.json')

def dedup(rows, key):
    seen = {}
    for x in rows:
        k = str(x[key])
        if k not in seen: seen[k] = x
    return list(seen.values())
sale, rent = dedup(sale, 'id'), dedup(rent, 'id')
lsale, lrent = dedup(lsale, '案號'), dedup(lrent, '案號')
# 591出租同址重複(同id不同來源已去重；另有同門牌同價雙掛牌保留、加註)
O = []
def w(s=''): O.append(s)

w('任務5A-4｜台北市中山區合江街55巷31號 300公尺內 完整盤點')
w(' centre 合江街55巷31號（門牌庫定位 北緯25.0517485 東經121.5433763）')
w(' 查詢日 2026-11-21｜實價登錄＝內政部 lvr 12季(112S4~115S3)、交易日≥2023-11-22(3年內)')
w(' 掛牌＝591(2026-11-21 中山區全量 3,018 件)＋信義房屋(台北市池 11-19~21)')
w(' 距離均為直線距離；門牌級定位，無門牌者標註近似方式。')
w('=' * 60)
w('【結論速覽】')
w(f' 591待售 300m 內：{len(sale)} 件｜信義待售 300m 內：{len(ssale)} 件（另有指定2件距離逾300m，見附錄乙）')
w(f' 591出租 300m 內：{len(rent)} 件｜信義出租路段命中：{len(srent)} 件（信義-hide門牌，距離待核）')
h55s = [x for x in lsale if '合江街55巷' in x['地址']]
h55r = [x for x in lrent if '合江街55巷' in x['地址']]
w(f' 實價登錄(3年內)：300m 內買賣 {len(lsale)} 件、租賃 {len(lrent)} 件；其中「合江街55巷」本巷：買賣 {len(h55s)} 件、租賃 {len(h55r)} 件')
w(f' ※合江街55巷本巷 3 年內買賣實價＝{len(h55s)}：已以關鍵字掃全 12 季原始檔（不拘距離）覆核；租賃 {len(h55r)} 件（見伍-1）。')
w('=' * 60)
w('壹、591 待售（300m 內、目前挂牌、共 %d 件）' % len(sale))
w(' ※今晨同巷案 591 21116672（誠美知寓 13.65坪 1,950萬）於今日從挂牌池消失（疑售出/下架），未列入目前挂牌。')
w(' ※21175331 華仁長安大廈挂牌 pin 距 296m（長安東路二段×遼寧街口邊緣），實際門牌以詳情頁為準。')
for x in sale:
    w(f" {x['距離m']}m｜591 {x['id']}｜{x.get('總價萬')}萬｜" + (f"{x.get('單價')}萬/坪｜" if x.get('單價') else '') +
      f"{x.get('權狀坪')}坪｜{x.get('型態') or ''}｜{x.get('格局') or ''}｜{x.get('樓層') or ''}｜屋齡{x.get('屋齡')}年")
    w(f"   {x.get('地址')}｜社區:{x.get('社區') or '—'}｜車位:{'有' if x.get('車位')==1 else '無' if x.get('車位')==0 else '—'}｜刊登:{x.get('刊登')}")
    w(f"   https://m.591.com.tw/v2/sale/{x['id']}")
w('=' * 60)
w('貳、信義房屋 待售（300m 內、共 %d 件；座標＝信義官方詳情頁）' % len(ssale))
for x in ssale:
    w(f" {x['距離m']}m｜信義 {x['code']}｜{x.get('價格萬')}萬｜{x.get('坪')}坪｜{x.get('建物') or ''}｜{x.get('格局') or ''}｜屋齡{x.get('屋齡')}年｜協力:{'是' if x.get('協力') else '否'}")
    w(f"   {x.get('地址')}")
    w(f"   {x['url']}")
w(' （300~330m 緩衝區件數已含於上；297m 件標註於距離）')
w('=' * 60)
w('參、591 出租（300m 內、目前刊登、共 %d 件）' % len(rent))
for x in rent:
    w(f" {x['距離m']}m｜591租 {x['id']}｜月租 {x.get('月租')}元｜{x.get('坪')}坪｜{x.get('型態')}｜{x.get('樣式') or ''}｜{x.get('格局') or ''}｜" + (f"刊登{x['刊登天']}天" if x.get('刊登天') else '刊登日未記'))
    w(f"   {x.get('地址')}｜https://rent.591.com.tw/rent-detail-{x['id']}.html")
w('=' * 60)
w('肆、信義房屋 出租（路段命中中山區合江街/龍江路/長春路/民生東路/興安街/遼寧街/復興北路/建國北路；共 %d 件）' % len(srent))
w(' ※信義租屋頁址僅揭露到「路段」級、不給門牌；「路段最近m」＝該路段任一門牌到中心的最小直線距離，僅供排序參考。')
for x in srent:
    w(f" 路段最近{x['路段最近m']}m｜信義租 {x['code']}｜月租 {x.get('月租')}元｜{x.get('坪')}坪｜{x.get('樓層') or ''}｜{x.get('格局') or ''}")
    w(f"   {x.get('地址(池)')}｜{(x.get('標題') or '')[:44]}")
    w(f"   {x['url']}")
w('=' * 60)
w('伍、實價登錄（內政部 lvr・3年內・300m 內）')
w('◆伍-1 合江街55巷本巷（Ed 指定重點）')
if not h55s: w(' 買賣：3年內 0 件（全 12 季關鍵字覆核無巷內買賣登錄）')
for x in h55r:
    w(f" 【55巷】{x['日']}｜租賃｜{x['地址']}｜月租 {x.get('月租元')}元｜{x.get('坪')}坪｜{x.get('層')}｜{x.get('建物型態')}｜格局 {x.get('格局')}｜租期 {x.get('租賃期間')}｜案號 {x['案號']}")
w('◆伍-2 300m 內買賣實價（按日近→遠，共 %d 件）' % len([x for x in lsale if '合江街55巷' not in x['地址']]))
for x in [x for x in lsale if '合江街55巷' not in x['地址']]:
    w(f" {x['日']}｜{x['距離m']}m({x['定位']})｜{x['地址']}")
    s = f"   {x.get('標的')}｜{x.get('建物型態')}｜{x.get('層')}｜總價 {x.get('總價萬')}萬"
    try:
        calc = round(float(x['總價萬']) / float(x['建坪']), 1)
        s += f"｜{calc}萬/坪(總價÷建坪)"
    except Exception:
        if x.get('單價萬每坪'): s += f"｜{x.get('單價萬每坪')}萬/坪"
    s += f"｜建坪 {x.get('建坪')}｜土地 {x.get('土地坪')}坪｜格局 {x.get('格局')}｜屋齡 {x.get('屋齡') or '—'}｜電梯{x.get('電梯') or '—'}"
    if x.get('車位'): s += f"｜車位:{x.get('車位')}"
    if x.get('備註'): s += f"｜備註:{str(x.get('備註'))[:40]}"
    w(s + f"｜案號 {x['案號']}")
w('◆伍-3 300m 內租賃實價（共 %d 件，不含55巷）' % len([x for x in lrent if '合江街55巷' not in x['地址']]))
for x in [x for x in lrent if '合江街55巷' not in x['地址']]:
    w(f" {x['日']}｜{x['距離m']}m({x['定位']})｜{x['地址']}")
    w(f"   月租 {x.get('月租元')}元｜{x.get('坪')}坪｜{x.get('出租型態') or ''}｜{x.get('層')}｜{x.get('建物型態')}｜格局 {x.get('格局')}｜租期 {x.get('租賃期間') or ''}｜案號 {x['案號']}")
w('=' * 60)
w('附錄甲・方法與缺口')
w(' 1. 300m 巷道路段集＝台北市門牌庫(202611) TM2 平面半徑掃描，共 55 個巷道/路段。')
w(' 2. 591：中山區掛牌全量 3,018 件→路段/門牌預篩 355 件→逐件開詳情取掛牌座標核對→300m 內 4 件。')
w(' 3. 信義待售池無座標，已逐件開詳情頁取官方座標；208 路段候選中 300m 內 10 件。')
w(' 4. 信義出租：官方僅揭露路段級地址，31 件全列於肆；如需逐件確認門牌須來電信義。')
w(' 5. 591出租座標為挂牌 pin（11-20/21 快照）；今日已復查在線。')
w(' 6. 實價定位：門牌級優先(標示「門牌」)、無門牌改巷道最近點(標示「巷近似」)、主幹路無巷號者以該路最近門牌點估算。')
w(' 7. 合江街55巷門牌庫僅 1–31 號共 14 筆（巷長約 120m）；巷內與 300m 圈重疊為全巷。')
w('附錄乙・指定物件（超出 300m，依指示列入）')
w(' 5152MB｜2,480萬｜25.66坪｜公寓｜台北市中山區合江街（標題「北大靜巷裝潢美居」）｜信義官方座標距中心 966m')
w('   https://www.sinyi.com.tw/buy/house/5152MB')
w(' 1906UZ｜3,488萬｜35.97坪｜公寓｜台北市中山區龍江路（標題「北大旁亮麗三樓美寓」）｜信義官方座標距中心 900m')
w('   https://www.sinyi.com.tw/buy/house/1906UZ')
w(' ※兩件位於合江街北端/民生東路一带（近台北市的北大=中山高中），與合江街55巷31號直線約 0.9~1.0 公里，不在 300 公尺內；已照列。')
fp = os.path.expanduser('~/HousePurchase/任務5A-4-中山區合江街55巷31號-300公尺-2026-11-21.txt')
open(fp, 'w', encoding='utf-8').write('\n'.join(O))
print(fp, len(O), 'lines')
print('sale', len(sale), 'rent', len(rent), 'ssale', len(ssale), 'srent', len(srent), 'lsale', len(lsale), 'lrent', len(lrent))
