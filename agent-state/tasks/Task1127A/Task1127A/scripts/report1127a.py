# 1127A 報告產生器：合併各來源 JSON → 純文字報告＋與上期增減/調價 diff（禁markdown/表格）
import sys, os, json, time, datetime
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *

def ld(f, default=None):
    try:
        return json.load(open(D + f, encoding='utf-8'))
    except Exception:
        return default if default is not None else []

sale591 = ld('sale_591.json'); saleSY = ld('sale_sinyi.json')
# 591 銷售連結正典（Ed 11-28 指正）：sale.591.com.tw/home/house/detail/2/<id>.html
for _r in sale591:
    if _r.get('id'):
        _r['url'] = f"https://sale.591.com.tw/home/house/detail/2/{_r['id']}.html"
# 已下架偵測：詳情 ware 空（qztry=1 且 addr 空）＝591 已下架，剔除並單列
_det = {}
try:
    for _ln in open(D + 'det_591.jsonl', encoding='utf-8'):
        _d = json.loads(_ln); _det[str(_d.get('id'))] = _d
except Exception:
    pass
sale591_off = [r for r in sale591 if (_det.get(str(r.get('id'))) or {}).get('qztry')
               and not (_det.get(str(r.get('id'))) or {}).get('addr')
               and not (_det.get(str(r.get('id'))) or {}).get('qz')]
sale591 = [r for r in sale591 if r not in sale591_off]
saleYC = ld('sale_yungcing.json'); salePTT = ld('sale_ptt.json'); salePTTs = ld('sale_ptt_supp.json')
rent591 = ld('rent_591.json'); rentSY = ld('rent_sinyi.json'); lvr = ld('lvr_rent.json')
nopin591 = ld('rent_591_nopin.json')
# Ed 12-01 新增：1km內銷售車位（池3km由 fetch_park_* 產出，此處報告層濾1km）
park591 = ld('park_591.json'); parkSY = ld('park_sinyi.json')
for _r in park591 + parkSY:
    _r.setdefault('型態', _r.get('車型') or '車位')
    _r['分類'] = park_class(str(_r.get('標題') or '') + ' ' + str(_r.get('車型') or ''))
parkR591 = ld('park_591_rent.json'); parkRSY = ld('park_sinyi_rent.json')

# Ed 11-29：套房加建物形態＋樓層回填；公寓/透天厝 5樓以上標 (>4)（電梯大樓套房原本即納入）
_shape_map, _floor_map = {}, {}
for _f in (D + 'rent_pins.jsonl', '/home/kevin/Task5/data/t5a4c/rent3k_pins.jsonl'):
    try:
        for _ln in open(_f, encoding='utf-8'):
            try:
                _d = json.loads(_ln)
                if _d.get('shape'):
                    _shape_map.setdefault(str(_d['id']), _d['shape'])
            except Exception:
                pass
    except FileNotFoundError:
        pass
try:
    for _ln in open(D + 'rent_floor.jsonl', encoding='utf-8'):
        try:
            _d = json.loads(_ln)
            if _d.get('floor'):
                _floor_map[str(_d['id'])] = _d['floor']
        except Exception:
            pass
except FileNotFoundError:
    pass
def rseg(r):
    k = str(r.get('id') or r.get('code'))
    sh = r.get('建物形態') or _shape_map.get(k) or ''
    fl = str(r.get('樓層') or '') or _floor_map.get(k, '')
    m = _re.match(r'^\s*(\d+)', fl) if fl else None
    hi = '(>4)' if (m and int(m.group(1)) >= 5 and sh in ('公寓', '透天厝')) else ''
    return str(r.get('型態') or '') + (('·' + sh) if sh else '') + (('·' + fl + hi) if fl else '')

# ── 口徑（Ed 11-28）：半徑 1 公里；銷售公寓限 2/3/4 樓 ──
import re as _re
RKM = 1000
FLOORS = (2, 3, 4)
def in_r(r):
    d = r.get('距離m')
    return isinstance(d, (int, float)) and d <= RKM
def fl_ok(r):
    m = _re.match(r'^\s*(\d+)', str(r.get('樓層') or ''))
    return bool(m) and int(m.group(1)) in FLOORS
n_all = len(sale591) + len(saleSY)
sale591 = [r for r in sale591 if in_r(r) and fl_ok(r)]
saleSY = [r for r in saleSY if in_r(r) and fl_ok(r)]
saleYC = [r for r in saleYC if in_r(r) and fl_ok(r)]
salePTT = [r for r in salePTT if in_r(r)]
rent591 = [r for r in rent591 if in_r(r) and '套房' in str(r.get('型態') or '')]
rentSY = [r for r in rentSY if in_r(r) and '套房' in str(r.get('型態') or '')]
lvr = [r for r in lvr if in_r(r)]
park591 = [r for r in park591 if in_r(r)]
parkSY = [r for r in parkSY if in_r(r)]
parkR591 = [r for r in parkR591 if in_r(r)]
parkRSY = [r for r in parkRSY if in_r(r)]

# ── 與上期 diff（口徑標籤制：換口徑首期自動重設基線） ──
SCOPE = '1km_f2-4_suite_dist'
STF = D + 'state.json'
_raw = json.load(open(STF, encoding='utf-8')) if os.path.exists(STF) else {}
prev = _raw.get('items', {}) if _raw.get('scope') == SCOPE else {}
scope_reset = _raw.get('scope') != SCOPE and bool(_raw)
cur = {}
def key(src, rec):
    return src + ':' + str(rec.get('id') or rec.get('code'))
for src, arr, pk in (('591售', sale591, '總價萬'), ('信義售', saleSY, '總價萬'), ('永慶售', saleYC, '總價萬'),
                     ('591租', rent591, '月租'), ('信義租', rentSY, '月租'),
                     ('591車', park591, '總價萬'), ('信義車', parkSY, '總價萬'),
                     ('591車租', parkR591, '月租'), ('信義車租', parkRSY, '月租')):
    for r in arr:
        cur[key(src, r)] = {'p': r.get(pk), 'a': (r.get('地址') or '')[:24]}
new = [k for k in cur if k not in prev]
gone = [k for k in prev if k not in cur]
chg = [(k, prev[k].get('p'), cur[k].get('p')) for k in cur if k in prev and prev[k].get('p') and cur[k].get('p') and prev[k]['p'] != cur[k]['p']]

today = time.strftime('%Y-%m-%d')
L = []
L.append('任務1127A 合江街55巷31號1公里｜公寓15坪以上・2至4樓銷售＋10坪以下套房出租＋銷售中車位＋出租車位(坡平/機械/平面但入口機械)｜' + today)
L.append('中心：台北市中山區合江街55巷31號（OSM驗證 25.056948,121.540387）半徑1公里；銷售公寓限2/3/4樓（樓層未知者排除）')
L.append('來源：591房屋交易／信義房屋／永慶房屋／PTT股板home-sale＋內政部實價登錄租賃對照（超出591＋信義要求的三家其他來源：永慶、PTT、實價登錄）')
L.append('')
L.append('【與上期比較】')
if scope_reset:
    L.append('本期起改新口徑（1公里・公寓2-4樓），基線已重設，增減比較自下期起生效')
else:
    L.append('新增 ' + str(len(new)) + ' 件；下架/離開範圍 ' + str(len(gone)) + ' 件；調價 ' + str(len(chg)) + ' 件')
if not scope_reset:
    for k in new[:20]:
        L.append('  新增：' + k + ' ' + cur[k]['a'] + ' ' + str(cur[k]['p'] or '?'))
    for k in gone[:20]:
        L.append('  下架：' + k + ' ' + prev[k]['a'] + ' 前價 ' + str(prev[k].get('p') or '?'))
    for k, a, b in chg[:20]:
        L.append('  調價：' + k + ' ' + cur[k]['a'] + ' ' + str(a) + ' → ' + str(b))
L.append('')

# ── 下架與重掛追蹤（watch_1127a 產出；Ed 11-29：下架先找同一標的物其他刊登頁面） ──
try:
    W = json.load(open(D + 'watch_status.json', encoding='utf-8'))
    L.append('【下架與重掛追蹤】（登記歷期曾列出全部標的；下架件先查同一標的物其他刊登頁面）')
    L.append('登記 %s 件｜在刊登 %s｜下架且有重掛 %s｜下架未見重掛 %s（含追蹤中舊件 %s）｜缺件待複核 %s｜池內掛列(非報告範圍) %s' % (
        W.get('total'), W.get('listed'), len(W.get('relisted') or []),
        len(W.get('off_none') or []), len(W.get('off_carry') or []), len(W.get('pending') or []),
        W.get('pool_hold', 0)))
    for g in W.get('relisted') or []:
        p0 = ('%s萬' % g['price']) if ('售' in g['key'] or ('車' in g['key'] and '租' not in g['key'])) else ('%s元/月' % g['price'])
        L.append('  下架有重掛：%s｜%s｜前價%s（%s確認下架｜%s）' % (
            g['key'], g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or ''))
        for h in g.get('relist') or []:
            hp = ('%s萬' % h['price']) if ('售' in h['key'] or ('車' in h['key'] and '租' not in h['key'])) else ((('%s元/月' % h['price']) if h.get('price') else '?'))
            L.append('      → 同一標的其他刊登：%s｜%s｜%s｜比對=%s｜%s' % (
                h['key'], hp, h.get('addr') or '', h.get('via') or '', h.get('url') or ''))
    for g in W.get('off_none') or []:
        p0 = ('%s萬' % g['price']) if ('售' in g['key'] or ('車' in g['key'] and '租' not in g['key'])) else ('%s元/月' % g['price'])
        L.append('  下架未見重掛：%s｜%s｜前價%s（%s｜%s；暫未見其他刊登，疑成交或停售，每期繼續重掃）' % (
            g['key'], g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or ''))
    # 追蹤中舊件（歷期確認下架、仍未見重掛）也全部列出（Ed 11-30）
    _reg = {}
    try:
        for _l in open(D + 'watchlist.jsonl', encoding='utf-8'):
            _r = json.loads(_l)
            _reg[_r['key']] = _r
    except Exception:
        pass
    _carry = [(_reg.get(k) or {'key': k}) if isinstance(k, str) else k for k in (W.get('off_carry') or [])]
    _carry.sort(key=lambda g: (g.get('off_since') or '', g['key']))
    if _carry:
        L.append('  ── 追蹤中舊件（歷期下架、至今仍未見重掛，每期繼續重掃）──')
    for g in _carry:
        p0 = ('%s萬' % g['price']) if ('售' in (g.get('key') or '') or ('車' in (g.get('key') or '') and '租' not in (g.get('key') or ''))) else (
            (('%s元/月' % g['price']) if g.get('price') else '?'))
        L.append('  未見重掛(追蹤中)：%s｜%s｜前價%s（%s下架｜%s）' % (
            g.get('key'), g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or ''))
    if W.get('pending'):
        L.append('  缺件待複核（佐證未定，續查）：' + '、'.join((W['pending'] or [])[:40]) +
                 ('…' if len(W['pending']) > 40 else ''))
    L.append('  ※下架件每期自動重掃重掛；欲停止追蹤某件請回覆「停追 <來源:編號>」。')
    L.append('')
    W_SUM = '下架追蹤：有重掛 %s 件、未見重掛 %s 件（新下架 %s／追蹤中 %s）、待複核 %s 件（明細見報告）' % (
        len(W.get('relisted') or []),
        len(W.get('off_none') or []) + len(W.get('off_carry') or []),
        len(W.get('off_none') or []), len(W.get('off_carry') or []), len(W.get('pending') or []))
except Exception:
    W_SUM = '下架追蹤：本期 watch 未產出'

def sale_block(title, arr, pgkey, note=''):
    L.append(title + '（' + str(len(arr)) + ' 件）' + note)
    for r in arr:
        pg = r.get(pgkey) or r.get('列表坪')
        per = ('每坪' + str(round(r['總價萬'] / pg, 1)) + '萬') if (r.get('總價萬') and pg) else ''
        L.append('  ' + str(r.get('總價萬') or '?') + '萬｜' + str(pg or '?') + '坪｜' + per +
                 '｜' + str(r.get('樓層') or '?') + '｜屋齡' + str(r.get('屋齡') or '?') +
                 '｜距中心' + str(r.get('距離m')) + 'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')

L.append('═══ 第一節 公寓15坪以上・2至4樓·正在銷售（1公里內）═══')
L.append('')
sale_block('一、591房屋交易（公寓；權狀坪正典）', sale591, '權狀坪', '（列表使用坪僅參考；無pin件另列於附錄二）')
sale_block('二、信義房屋（公寓；權狀坪）', saleSY, '權狀坪')
sale_block('三、永慶房屋（公寓；建坪）※僅各區頁面前32筆之範圍內件', saleYC, '建坪')
sale_block('四、PTT個人賣盤（home-sale近期[賣/台北].Range；條件欄位為發文自報）', salePTT, '坪')
if salePTTs:
    L.append('四-附 PTT其他臺北市賣盤（未能門牌定位或坪數不符，僅供人工核對 ' + str(len(salePTTs)) + ' 件）')
    for r in salePTTs[:15]:
        L.append('  ' + r['標題'] + '｜' + (r.get('地址') or '內文無地址') + '｜' + str(r.get('坪') or '?') + '坪｜' + str(r.get('總價萬') or '?') + '萬｜' + r['url'])
    L.append('')

L.append('═══ 第二節 10坪以下·正在出租套房（1公里內・僅獨立/分租套房，雅房已排除；含電梯大樓套房；公寓/透天厝5樓以上標(>4)）═══')
L.append('')
allsort = sorted(rent591 + rentSY, key=lambda x: x.get('月租') or 0)
rs = [x['月租'] for x in allsort if x.get('月租')]
if rs:
    rs2 = sorted(rs)
    L.append('租金統計（591＋信義掛牌 ' + str(len(rs)) + ' 件）：最低 ' + str(rs2[0]) + '、中位 ' + str(rs2[len(rs2) // 2]) +
             '、最高 ' + str(rs2[-1]) + ' 元/月')
    per = sorted([x['每坪'] for x in allsort if x.get('每坪')])
    if per:
        L.append('每坪月租：中位 ' + str(per[len(per) // 2]) + ' 元/坪（' + str(len(per)) + ' 件有坪數）')
L.append('')
sale_block2 = lambda title, arr: None
L.append('五、591房屋交易套房（' + str(len(rent591)) + ' 件，依距離排序）')
for r in sorted(rent591, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9):
    L.append('  ' + str(r.get('月租')) + '元/月｜' + str(r.get('坪') or '?') + '坪｜每坪' + str(r.get('每坪') or '?') +\
             '｜' + rseg(r) + '｜距中心' + str(r.get('距離m')) +
             'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
L.append('')
L.append('六、信義房屋套房（' + str(len(rentSY)) + ' 件，依距離排序）')
for r in sorted(rentSY, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9):
    L.append('  ' + str(r.get('月租')) + '元/月｜' + str(r.get('坪') or '?') + '坪｜每坪' + str(r.get('每坪') or '?') +\
             '｜' + rseg(r) + '｜距中心' + str(r.get('距離m')) +
             'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
L.append('')
L.append('七、實價登錄租賃對照（內政部LVR 12季・同條件套房≤10坪・1公里內 ' + str(len(lvr)) + ' 件，僅列近2年，依日期新到舊）')
lat = [r for r in lvr if r.get('近期')]
for r in sorted(lat, key=lambda x: -(int(x['日'].replace('/', '')) if x.get('日') else 0))[:60]:
    L.append('  ' + str(r.get('日')) + '｜' + str(r.get('月租')) + '元/月｜' + str(r.get('坪')) + '坪｜每坪' +\
             str(r.get('每坪')) + '｜' + str(r.get('出租型態') or r.get('型態')) + str(r.get('層')) + '｜距中心' + str(r.get('距離m')) +
             'm｜' + r.get('地址', '') + '｜案號' + r.get('案號', ''))
if len(lat) > 60:
    L.append('  …（近2年共 ' + str(len(lat)) + ' 件，完整清單見檔案末）')
L.append('')

L.append('═══ 第三節 車位·正在銷售（1公里內，Ed 12-01 新增口徑）═══')
L.append('')
def park_block(title, arr):
    L.append(title + '（' + str(len(arr)) + ' 件，依距離排序）')
    for r in sorted(arr, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9):
        L.append('  ' + str(r.get('總價萬') or '?') + '萬｜' + str(r.get('坪') or '?') + '坪｜[' + (r.get('分類') or '未標') + ']' +
                 (r.get('車型') or '') + '｜單價' + str(r.get('單價') or '?') + '萬/坪｜' + (r.get('標題') or '') +
                 '｜距中心' + str(r.get('距離m')) + 'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')
park_block('八、591房屋交易（車位・坡道/塔式/平面形態）', park591)
park_block('九、信義房屋（車位）', parkSY)
if not park591 and not parkSY:
    L.append('（本期1公里內查無銷售中車位掛牌）')
    L.append('')

L.append('═══ 第四節 車位·出租（1公里內，Ed 12-02 新增口徑・分三類）═══')
L.append('')
parkR_all = parkR591 + parkRSY
for cls_name in ('坡平', '機械', '平面但入口機械', '未標'):
    grp = [r for r in parkR_all if (r.get('分類') or '未標') == cls_name]
    if cls_name == '未標' and not grp:
        continue
    L.append('【' + cls_name + '車位】' + str(len(grp)) + ' 件（依距離排序）')
    if cls_name == '未標':
        L.append('  （標題與掛牌資訊未註明車位形態，需來電確認）')
    for r in sorted(grp, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9):
        L.append('  ' + str(r.get('月租') or '?') + '元/月｜' + str(r.get('坪') or '?') + '坪｜' +
                 str(r.get('每坪') or '?') + '元/坪｜' + (r.get('來源') or '') + '｜' + (r.get('標題') or '') +
                 '｜距中心' + str(r.get('距離m')) + 'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')
if not parkR_all:
    L.append('（本期1公里內查無車位出租掛牌）')
    L.append('')

L.append('═══ 附錄 ═══')
if nopin591:
    L.append('附錄一 591出租無pin件（' + str(len(nopin591)) + ' 件，平台未提供座標，僅備查）')
    for r in nopin591[:20]:
        L.append('  ' + str(r.get('月租')) + '元｜' + str(r.get('坪') or '?') + '坪｜' +
                 _floor_map.get(str(r.get('id')), '') + '｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')
L.append('方法說明：本期口徑＝半徑1公里、銷售公寓限2/3/4樓（樓層未知排除）、無座標件排除；坪數以詳情頁權狀坪數為正典（列表僅參考）；距離以物件實際座標（591詳情pin／信義detailData／門牌庫實測／OSM），禁行政區中心近似；永慶僅各區列表前32筆；PTT為個人發文自報條件；門牌定位用民政局門牌庫（中心真值校±3m）。')
txt = '\n'.join(L) + '\n'
fn = os.path.expanduser(f'~/Task1127A/任務1127A-合江街1km-公寓2至4樓銷售與套房租金-{today}.txt')
open(fn, 'w', encoding='utf-8').write(txt)
json.dump({'scope': SCOPE, 'items': cur}, open(STF, 'w', encoding='utf-8'), ensure_ascii=False)

# ── 存档器輸入（Ed 12-01：本期列出的全部標的一律存快照＋欄位明細，防下架失憶）──
ITEMS = {}
for _src, _arr, _pk, _kind in (('591售', sale591, '總價萬', 'sale'), ('信義售', saleSY, '總價萬', 'sale'),
                               ('永慶售', saleYC, '總價萬', 'sale'), ('PTT售', salePTT, '總價萬', 'sale'),
                               ('591租', rent591, '月租', 'rent'), ('信義租', rentSY, '月租', 'rent'),
                               ('591車', park591, '總價萬', 'park'), ('信義車', parkSY, '總價萬', 'park'),
                               ('591車租', parkR591, '月租', 'parkrent'), ('信義車租', parkRSY, '月租', 'parkrent')):
    for r in _arr:
        ITEMS[key(_src, r)] = {'src': _src, 'kind': _kind,
            'id': str(r.get('id') or r.get('code') or ''),
            'u': r.get('url') or '', 't': (r.get('標題') or '')[:150],
            'addr': r.get('地址') or '', 'p': r.get(_pk),
            'pg': r.get('權狀坪') or r.get('坪') or r.get('列表坪') or r.get('建坪'),
            'floor': str(r.get('樓層') or ''), 'age': str(r.get('屋齡') or ''),
            'km': r.get('距離m'), 'form': r.get('型態') or r.get('建物形態') or '',
            'lay': r.get('格局') or ''}
for _k, _v in ITEMS.items():
    if _v['id']:
        if _v.get('form') in ('', None) and _v['kind'] == 'rent':
            _v['form'] = _shape_map.get(_v['id'], '') or _v.get('form')
        if not _v['floor']:
            _v['floor'] = _floor_map.get(_v['id'], '')
json.dump(ITEMS, open(D + 'report_items.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('REPORT', fn)
print('件數：591售', len(sale591), '信義售', len(saleSY), '永慶售', len(saleYC), 'PTT售', len(salePTT),
      '｜591租', len(rent591), '信義租', len(rentSY), 'LVR租近2年', len(lat),
      '｜591車', len(park591), '信義車', len(parkSY),
      '｜車租', len(parkR591) + len(parkRSY),
      '（坡平', sum(1 for r in parkR591 + parkRSY if r.get('分類') == '坡平'),
      '機械', sum(1 for r in parkR591 + parkRSY if r.get('分類') == '機械'),
      '平面入口機械', sum(1 for r in parkR591 + parkRSY if r.get('分類') == '平面但入口機械'), '未標', sum(1 for r in parkR591 + parkRSY if r.get('分類') not in ('坡平', '機械', '平面但入口機械')), '）')
if scope_reset:
    print('diff 新口徑基線已重設，下期起可比對')
else:
    print('diff 新增', len(new), '下架', len(gone), '調價', len(chg))
print(W_SUM)
print('MEDIA:' + fn)
