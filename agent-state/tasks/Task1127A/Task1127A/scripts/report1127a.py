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
# Ed 12-02：排除純機械車位（坡道機械屬之；平面但入口機械的車位本體是平面，保留）
park591 = [r for r in park591 if r['分類'] != '機械']
parkSY = [r for r in parkSY if r['分類'] != '機械']
# 12-09 修：信義車位層混入「含車位價」的房屋（如1998萬精裝兩房加車位）——
# 真車位頁單價欄註「此物件為車位」；註「含車位(及加蓋)詳洽」或標題帶坪數格局者踢出。
import re as _re_np
def _house_not_park(r):
    t = str(r.get('標題') or '')
    up = str(r.get('單價') or '')
    if '此物件為車位' in up:
        return False
    if '含車位' in up:
        return True
    if _re_np.search(r'[兩一二三四五六1-6]\s*[房廳]|套房|住宅|透天|店面', t):
        return True
    try:
        return float(r.get('坪')) > 25
    except (TypeError, ValueError):
        return False
parkSY = [r for r in parkSY if not _house_not_park(r)]
# Ed 12-09：車位售價上限 400 萬（排除停車塔/整層車位交易等超大標的）
def _park_price_ok(r):
    try:
        return float(r.get('總價萬')) <= 400
    except (TypeError, ValueError):
        return True
park591 = [r for r in park591 if _park_price_ok(r)]
parkSY = [r for r in parkSY if _park_price_ok(r)]
parkR591 = [r for r in ld('park_591_rent.json') if r.get('分類') != '機械']
parkRSY = [r for r in ld('park_sinyi_rent.json') if r.get('分類') != '機械']
parkRSY = [r for r in parkRSY if not _house_not_park(r)]
# Ed 12-02 三來源方案1+3：停車市場 ohmi（售+租）＋ PTT home-sale 車位出租（純機械同規則排除）
parkOH = [r for r in ld('park_ohmi.json') if r.get('分類') != '機械']
parkOH = [r for r in parkOH if _park_price_ok(r)]
parkROH = [r for r in ld('park_ohmi_rent.json') if r.get('分類') != '機械']
parkRPTT = [r for r in ld('park_ptt_rent.json') if r.get('分類') != '機械']
for _r in parkOH + parkROH + parkRPTT:
    _r.setdefault('形態', _r.get('分類') or '車位')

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
parkOH = [r for r in parkOH if in_r(r)]
parkROH = [r for r in parkROH if in_r(r)]
parkRPTT = [r for r in parkRPTT if in_r(r)]

# ── 與上期 diff（口徑標籤制：換口徑首期自動重設基線） ──
SCOPE = '1km_f2-4_suite_dist_nomech'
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
                     ('ohmi車', parkOH, '總價萬'),
                     ('591車租', parkR591, '月租'), ('信義車租', parkRSY, '月租'),
                     ('ohmi車租', parkROH, '月租'), ('PTT車租', parkRPTT, '月租')):
    for r in arr:
        cur[key(src, r)] = {'p': r.get(pk), 'a': (r.get('地址') or '')[:24]}
new = [k for k in cur if k not in prev]
gone = [k for k in prev if k not in cur]
chg = [(k, prev[k].get('p'), cur[k].get('p')) for k in cur if k in prev and prev[k].get('p') and cur[k].get('p') and prev[k]['p'] != cur[k]['p']]

today = time.strftime('%Y-%m-%d')
L = []
L.append('任務1127A 合江街55巷31號1公里｜公寓15坪以上・2至4樓銷售＋10坪以下套房出租＋銷售中車位＋出租車位(坡平/平面但入口機械，已排除純機械)｜' + today)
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
    import re as _re, glob as _glob
    PDFD = '/mnt/d/h-data/1127a-archive/pdf/'
    _snapcache = {}
    def _snap(k):
        safe = _re.sub(r'[^0-9A-Za-z_-]', '_', k)
        if safe not in _snapcache:
            fs = sorted(_glob.glob(PDFD + safe + '__*.pdf'))
            _snapcache[safe] = fs[-1] if fs else ''
        return _snapcache[safe]
    _poolmap = {}  # id → 池列，重掛件補坪數/樓層用正常欄位
    for _rows, _kk in ((sale591, '591售'), (saleSY, '信義售')):
        for _r in _rows:
            _poolmap[_kk + ':' + str(_r.get('id') or _r.get('code'))] = _r
    _APXRL = []  # 檔尾附錄：下架標的完整刊登清單（Ed 12-03）
    for g in W.get('relisted') or []:
        p0 = ('%s萬' % g['price']) if ('售' in g['key'] or ('車' in g['key'] and '租' not in g['key'])) else ('%s元/月' % g['price'])
        L.append('  下架有重掛：%s｜%s｜前價%s（%s確認下架｜%s）' % (
            g['key'], g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or ''))
        _rl = g.get('relist') or []
        _APXRL.append((g, _rl))
        if _rl:
            def _num(h):
                m = _re.search(r'(\d+)', h['key'].split(':')[-1])
                return int(m.group(1)) if m else 0
            h = max(_rl, key=_num)  # 最新掛牌代碼＝現主刊登，正常列出＋標(下架過)；全清單見附錄三
            _isell = '售' in h['key'] or ('車' in h['key'] and '租' not in h['key'])
            hp = ('%s萬' % h['price']) if _isell else (('%s元/月' % h['price']) if h.get('price') else '?')
            _pr = _poolmap.get(h['key']) or {}
            _seg = [hp]
            _pgv = _pr.get('權狀坪') or _pr.get('坪')
            if _pgv:
                _seg.append('%s坪' % _pgv)
                _seg.append('%s萬/坪' % round(h['price'] / float(_pgv), 1) if h.get('price') else '?')
            if _pr.get('樓層'):
                _seg.append(str(_pr['樓層']))
            _seg.append(h.get('addr') or '')
            _seg.append('比對=' + (h.get('via') or ''))
            _seg.append('（下架過）')
            _seg.append(h.get('url') or '')
            L.append('      → 現刊登：' + '｜'.join(x for x in _seg if x))
    for g in W.get('off_none') or []:
        p0 = ('%s萬' % g['price']) if ('售' in g['key'] or ('車' in g['key'] and '租' not in g['key'])) else ('%s元/月' % g['price'])
        _sn = _snap(g['key'])
        L.append('  下架未見重掛：%s｜%s｜前價%s（%s｜%s；暫未見其他刊登，疑成交或停售，每期繼續重掃）%s' % (
            g['key'], g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or '',
            ('｜快照=' + _sn) if _sn else '｜快照=尚無（本期起補檔）'))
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
        _sn = _snap(g.get('key') or '')
        L.append('  未見重掛(追蹤中)：%s｜%s｜前價%s（%s下架｜%s）%s' % (
            g.get('key'), g.get('addr') or '', p0, g.get('off_since') or '', g.get('ev') or '',
            ('｜快照=' + _sn) if _sn else '｜快照=尚無（本期起補檔）'))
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
# Ed 12-03：套房≥3 或 衛浴≥3 的銷售公寓另歸「多套房收租型」（四-A節）；原阵列不動保 watch key 穩定
SHAP = {}
try:
    for _ln in open(D + 'sale_shape.jsonl', encoding='utf-8'):
        _r0 = json.loads(_ln)
        SHAP[str(_r0['id'])] = _r0
except FileNotFoundError:
    pass
def _multi(r, is591):
    if is591:
        s = SHAP.get(str(r.get('id'))) or {}
        bt, su = int(s.get('toilet') or 0), int(s.get('suite_t') or 0)
        r['_rm'] = s.get('room')
    else:
        _m = re.search(r'(\d+)\s*衛', str(r.get('格局') or ''))
        bt, su = (int(_m.group(1)) if _m else 0), 0
    return bt >= 3 or su >= 3, bt, su
sale591M, sale591A = [], []
for r in sale591:
    f, bt, su = _multi(r, True)
    r['_bt'], r['_su'] = bt, su
    (sale591M if f else sale591A).append(r)
saleSYM, saleSYA = [], []
for r in saleSY:
    f, bt, su = _multi(r, False)
    r['_bt'], r['_su'] = bt, su
    (saleSYM if f else saleSYA).append(r)
sale_block('一、591房屋交易（公寓；權狀坪正典）', sale591A, '權狀坪', '（列表使用坪僅參考；無pin件另列於附錄二；多套房收租型見四-A節）')
sale_block('二、信義房屋（公寓；權狀坪）', saleSYA, '權狀坪', '（多套房收租型見四-A節）')
sale_block('三、永慶房屋（公寓；建坪）※僅各區頁面前32筆之範圍內件', saleYC, '建坪')
sale_block('四、PTT個人賣盤（home-sale近期[賣/台北].Range；條件欄位為發文自報）', salePTT, '坪')
if salePTTs:
    L.append('四-附 PTT其他臺北市賣盤（未能門牌定位或坪數不符，僅供人工核對 ' + str(len(salePTTs)) + ' 件）')
    for r in salePTTs[:15]:
        L.append('  ' + r['標題'] + '｜' + (r.get('地址') or '內文無地址') + '｜' + str(r.get('坪') or '?') + '坪｜' + str(r.get('總價萬') or '?') + '萬｜' + r['url'])
    L.append('')

# 四-A、多套房收租型（Ed 12-03：套房≥3 或 衛浴≥3）
saleM = sorted(sale591M + saleSYM, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9)
L.append('四-A、公寓銷售—多套房收租型（套房≥3 或 衛浴≥3；共 ' + str(len(saleM)) + ' 件＝591 ' + str(len(sale591M)) + '＋信義 ' + str(len(saleSYM)) + '，依距離排序）')
for r in saleM:
    pgM = r.get('權狀坪') or r.get('建坪') or r.get('列表坪')
    perM = ('每坪' + str(round(r['總價萬'] / pgM, 1)) + '萬') if (r.get('總價萬') and pgM) else ''
    tagM = ('套房' + str(r.get('_su')) + '間・衛浴' + str(r.get('_bt'))) if r.get('_su') else \
           (('格局' + str(r.get('_rm')) + '房' + str(r.get('_bt')) + '衛') if r.get('_rm') else ('衛浴' + str(r.get('_bt')) + '・格局' + str(r.get('格局') or '?')))
    L.append('  ' + str(r.get('總價萬') or '?') + '萬｜' + str(pgM or '?') + '坪｜' + perM +
             '｜' + str(r.get('樓層') or '?') + '｜屋齡' + str(r.get('屋齡') or '?') +
             '｜距中心' + str(r.get('距離m')) + 'm｜' + tagM + '｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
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

L.append('═══ 第三節 車位·正在銷售（1公里內，Ed 12-01 新增口徑・已排除純機械車位）═══')
L.append('')
def park_block(title, arr):
    L.append(title + '（' + str(len(arr)) + ' 件，依距離排序）')
    for r in sorted(arr, key=lambda x: x.get('距離m') if isinstance(x.get('距離m'), (int, float)) else 9e9):
        L.append('  ' + str(r.get('總價萬') or '?') + '萬｜' + str(r.get('坪') or '?') + '坪｜[' + (r.get('分類') or '未標') + ']' +
                 (r.get('車型') or '') + '｜單價' + str(r.get('單價') or '?') + '萬/坪｜' + (r.get('標題') or '') +
                 '｜距中心' + str(r.get('距離m')) + 'm｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')
park_block('八、591房屋交易（車位・坡道/塔式/平面形態，已排除純機械）', park591)
park_block('九、信義房屋（車位）', parkSY)
park_block('十、停車市場 ohmi（車位）', parkOH)
if not park591 and not parkSY and not parkOH:
    L.append('（本期1公里內查無銷售中車位掛牌）')
    L.append('')

L.append('═══ 第四節 車位·出租（1公里內，Ed 12-02 新增口徑・坡平/平面但入口機械，已排除純機械車位）═══')
L.append('')
parkR_all = parkR591 + parkRSY + parkROH + parkRPTT
for cls_name in ('坡平', '平面但入口機械', '未標'):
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

# ── 第五節 實價登錄（公寓買賣・近一年・1km）Ed 12-09 新增 ──
lvra = ld('lvr_apt_1k.json')
L.append('═══ 第五節 實價登錄（公寓買賣・1公里內・近一年・內政部案號）═══')
L.append('')
if lvra:
    _ups = sorted(x['每坪萬'] for x in lvra if x.get('每坪萬'))
    if _ups:
        L.append('摘要：%d 件｜每坪中位數 %s萬/坪｜區間 %s～%s萬/坪（成屋買賣、含所有樓層）' % (
            len(lvra), _ups[len(_ups) // 2], _ups[0], _ups[-1]))
    import datetime as _dt
    _nowy = _dt.date.today().year
    for x in lvra:
        _ay = ''
        _cy = (x.get('屋齡年') or '')[:3]
        if _cy.isdigit() and len(_cy) == 3:
            _ay = '｜屋齡%d年' % (_nowy - (int(_cy) + 1911))
        L.append('  ' + str(x.get('日期')) + '｜' + str(x.get('總價萬') or '?') + '萬｜' +
                 str(x.get('每坪萬') or '?') + '萬/坪｜' + (x.get('區') or '') + (x.get('地址') or '').replace('臺北市', '') +
                 '｜' + (x.get('樓層') or '?') + ('(共%s層)' % x['總樓層'] if x.get('總樓層') else '') +
                 '｜' + (x.get('格局') or '') + _ay +
                 '｜距中心' + str(x.get('距離m')) + 'm' +
                 ('｜備註:' + x['備註'].rstrip('；;') if x.get('備註') else '') +
                 '｜案號 ' + str(x.get('案號')))
    L.append('')
else:
    L.append('（近一年查無1公里內公寓買賣實價登錄）')
    L.append('')

L.append('═══ 附錄 ═══')
if nopin591:
    L.append('附錄一 591出租無pin件（' + str(len(nopin591)) + ' 件，平台未提供座標，僅備查）')
    for r in nopin591[:20]:
        L.append('  ' + str(r.get('月租')) + '元｜' + str(r.get('坪') or '?') + '坪｜' +
                 _floor_map.get(str(r.get('id')), '') + '｜' + (r.get('地址') or '') + '｜' + r.get('url', ''))
    L.append('')
# 附錄三：下架標的完整刊登清單（Ed 12-03：正文只列1頁現刊登，全部刊登頁面在此補齊）
try:
    if _APXRL:
        L.append('附錄三 下架標的完整刊登清單（正文每件僅列現刊登1頁，此處列全部找到之刊登頁面；快照目錄 ' + PDFD + '）')
        for g, _rl in _APXRL:
            L.append('  %s｜%s｜前價%s｜共 %d 個刊登頁面' % (
                g['key'], g.get('addr') or '', ('%s萬' % g['price']) if ('售' in g['key'] or ('車' in g['key'] and '租' not in g['key'])) else ('%s元/月' % g['price']), len(_rl)))
            for h in _rl:
                hp = ('%s萬' % h['price']) if ('售' in h['key'] or ('車' in h['key'] and '租' not in h['key'])) else (('%s元/月' % h['price']) if h.get('price') else '?')
                L.append('    - %s｜%s｜%s｜比對=%s｜%s' % (h['key'], hp, h.get('addr') or '', h.get('via') or '', h.get('url') or ''))
        L.append('')
except Exception:
    pass
L.append('方法說明：本期口徑＝半徑1公里、銷售公寓限2/3/4樓（樓層未知排除）、無座標件排除；坪數以詳情頁權狀坪數為正典（列表僅參考）；距離以物件實際座標（591詳情pin／信義detailData／門牌庫實測／OSM），禁行政區中心近似；永慶為各區「公寓_kw」關鍵字頁全分頁；PTT為個人發文自報條件；門牌定位用民政局門牌庫（中心真值校±3m）；實價登錄節＝內政部買賣申報季檔（成屋、建物型態＝公寓、近一年、門牌庫定位≤1km、同一案號跨季去重）。')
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
                               ('ohmi車', parkOH, '總價萬', 'park'),
                               ('591車租', parkR591, '月租', 'parkrent'), ('信義車租', parkRSY, '月租', 'parkrent'),
                               ('ohmi車租', parkROH, '月租', 'parkrent'), ('PTT車租', parkRPTT, '月租', 'parkrent')):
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
        if _v['src'] == '591售' and not _v['lay']:  # Ed 12-03：591售格局入存檔（X房X衛）
            _s = SHAP.get(str(_v['id'])) or {}
            if _s.get('room') or _s.get('toilet'):
                _v['lay'] = '%s房%s衛' % (_s.get('room') or '?', _s.get('toilet') or '?')
json.dump(ITEMS, open(D + 'report_items.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('REPORT', fn)
print('件數：591售', len(sale591), '信義售', len(saleSY), '永慶售', len(saleYC), 'PTT售', len(salePTT),
      '｜591租', len(rent591), '信義租', len(rentSY), 'LVR租近2年', len(lat),
      '｜591車', len(park591), '信義車', len(parkSY), 'ohmi車', len(parkOH),
      '｜車租(排純機械)', len(parkR591) + len(parkRSY) + len(parkROH) + len(parkRPTT),
      '（坡平', sum(1 for r in parkR591 + parkRSY + parkROH + parkRPTT if r.get('分類') == '坡平'),
      '平面入口機械', sum(1 for r in parkR591 + parkRSY + parkROH + parkRPTT if r.get('分類') == '平面但入口機械'), '未標', sum(1 for r in parkR591 + parkRSY + parkROH + parkRPTT if r.get('分類') not in ('坡平', '平面但入口機械')), '）')
if scope_reset:
    print('diff 新口徑基線已重設，下期起可比對')
else:
    print('diff 新增', len(new), '下架', len(gone), '調價', len(chg))
print(W_SUM)
print('MEDIA:' + fn)
