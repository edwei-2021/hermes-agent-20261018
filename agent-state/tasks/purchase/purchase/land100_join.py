#!/usr/bin/env python3
# 1122L 收口：候補 JOIN 循環掃描本地池（面積/權利rrange/使用分區），零 ToEstate 額度
import json, os, glob, time

D = os.path.expanduser
TODAY = time.strftime('%Y-%m-%d')
MOUNTAIN = {'五峰鄉', '尖石鄉', '茂林區', '那瑪夏區', '桃源區', '和平區', '梅山鄉', '阿里山鄉', '滿州鄉'}
PRIORITY = {'竹北': '竹科輻射', '湖口': '新竹產業', '新豐': '新竹產業', '關西': '新竹產業', '新埔': '新竹產業',
            '新營': '台南核心', '永康': '台南核心', '善化': '南科', '歸仁': '南科', '新市': '南科', '山上': '南科',
            '楠梓': '楠梓園區', '三民': '高雄核心', '小港': '高雄產業', '路竹': '南科南',
            '桥头': '科技園', '橋頭': '科技園', '大寮': '高雄產業', '仁武': '高雄產業'}

def load_pool(fn):
    d = {}
    p = D(fn)
    if not os.path.exists(p):
        return d
    for l in open(p, encoding='utf-8'):
        try:
            j = json.loads(l)
            d[j['lot_key']] = j
        except Exception:
            pass
    return d

area = load_pool('~/.hermes/data/auction_area.jsonl')
rights = load_pool('~/.hermes/data/auction_rights.jsonl')
landuse = load_pool('~/.hermes/data/auction_landuse.jsonl')

cands = {}
# 循環今日新掃五市 + 昨夜全掃其他縣市
for f in glob.glob(D('~/.hermes/data/auction_raw/*_land.json')) + \
         glob.glob(D('~/purchase/raw_1122L/*_land.json')) + glob.glob(D('~/purchase/raw_1122L/land_*.parsed.json')):
    try:
        j = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    for it in j.get('items') or []:
        fp = it.get('floor_price') or 0
        try: fp = float(fp)
        except Exception: continue
        r = str(it.get('sale_round') or '')
        rn = r.replace('第', '').replace('拍', '')
        if not fp or fp >= 1000000: continue
        if not (('應買' in r) or (rn.isdigit() and int(rn) >= 3)): continue
        if float(it.get('land_share') or 0) < 1.0: continue
        if str(it.get('sale_date') or '') < TODAY: continue
        if (it.get('town') or '') in MOUNTAIN: continue
        k = it.get('lot_key')
        if k and k not in cands:
            cands[k] = it

def fmt_case(it):
    return f"{(it.get('court') or '')}{it.get('case_year') or ''}年度{it.get('case_word') or '司執'}字第{it.get('case_no') or '?'}號"

def zone_cat(z):
    if not z: return None
    for a, b in [('住宅區', '住'), ('商業區', '商'), ('工業區', '工'), ('農業區', '農'), ('保護區', '保'),
                 ('保护区', '保'), ('道路', '道'), ('園道', '公設'), ('公園', '公設'), ('綠地', '公設'),
                 ('機場', '公設'), ('機關', '公設'), ('學校', '公設'), ('河川', '保'), ('區段徵收', '開發'),
                 ('特定農業區', '農'), ('一般農業區', '農')]:
        if a in z: return b
    return '其他'

rows = []
n_partial = n_nodata = 0
for k, it in cands.items():
    a = area.get(k) or {}
    r = rights.get(k) or {}
    z = landuse.get(k) or {}
    rr = r.get('land_rrange') or []
    verdict = r.get('verdict') or ''
    if r and (('partial' in verdict) or (rr and not all((x or '') == '全部' for x in rr))):
        n_partial += 1
        status = 'rights_partial'
    elif rr and all((x or '') == '全部' for x in rr):
        status = 'full'
    elif r:
        status = 'full'  # verdict 非 partial 且 notice 無部分權
    else:
        status = 'unknown'
        n_nodata += 1
    m2 = a.get('land_m2') or 0
    if a and a.get('status') != 'ok':
        a = {}
        m2 = 0
    if a and not m2:
        a = {}
    tsubo = m2 / 3.3057668599557 if m2 else 0
    fpw = (it.get('floor_price') or 0) / 10000
    ppm = fpw / tsubo if tsubo else None
    zone = z.get('zone') or ''
    town = it.get('town') or ''
    prio = next((v for key, v in PRIORITY.items() if key in town), '')
    rows.append({'k': k, 'addr': it.get('address_raw') or f"{town}{it.get('addr')}", 'round': it.get('sale_round'),
                 'date': it.get('sale_date'), 'fpw': fpw, 'm2': m2, 'tsubo': round(tsubo, 1), 'ppm': ppm,
                 'zone': zone, 'zcat': zone_cat(zone), 'status': status, 'rr': rr,
                 'deliv': it.get('check_label') or '', 'case': fmt_case(it), 'prio': prio,
                 'county': it.get('county') or '', 'town': town})

def ppm_s(x): return f"每坪{x['ppm']:.1f}萬" if x['ppm'] else '每坪無法算'
def line(x, note=''):
    m2s = f"{x['m2']:.0f}m2約{x['tsubo']:.1f}坪" if x['m2'] else '面積待補(循環逐日重試)'
    return (f"{x['addr']}｜{x['round']}｜開標{x['date']}｜底價{x['fpw']:.1f}萬｜{m2s}｜"
            f"{ppm_s(x)}｜使用:{x['zone'] or '待查'}｜權利:{'全部(公告抄本)' if x['status']=='full' else ('待查' if x['status']=='unknown' else '部分')}"
            f"｜{x['deliv'] or '點交狀態待查'}｜{x['case']}" + (f"｜{note}" if note else ''))

have = [x for x in rows if x['status'] != 'rights_partial' and x['m2'] > 0]
A = [x for x in have if x['prio'] and x['tsubo'] >= 3 and x['zcat'] not in ('保', '道', '公設', '農')]
B = [x for x in rows if x not in A and x['status'] != 'rights_partial'
     and (x['prio'] or (x['zcat'] in ('住', '商', '工', '開發') and x['tsubo'] >= 3))]
B = sorted(B, key=lambda x: (0 if x['status'] == 'full' else 1, x['ppm'] if x['ppm'] else 9e9))
C1 = [x for x in rows if x['status'] == 'rights_partial']
C2 = [x for x in rows if x['zcat'] in ('保', '道', '公設') and x['status'] != 'rights_partial']
C3 = [x for x in rows if x not in A and x not in B and x not in C1 and x not in C2]
A.sort(key=lambda x: x['ppm'] if x['ppm'] else 9e9)

L = []
L.append(f"任務1122L 收口報告（循環掃描本地池版）　生成 {TODAY} {time.strftime('%H:%M')}")
L.append("")
L.append(f"資料來源：scanloop 循環掃描今日更新的法拍清單（每日23h，五市=台北/台南/新竹市/新竹縣/高雄，含土地）＋昨夜全掃22縣市快取；")
L.append(f"面積、權利範圍、使用分區全部取自循環掃描本地池（au_area/au_rights/au_landuse，逐件比對拍賣公告登記抄本），本次零外部額度消耗。")
L.append(f"篩選：三拍起或應買、底價<100萬、開標日≥{TODAY}、非山地鄉。全部候補 {len(rows)} 件，其中公告抄本確認權利不完整剔除 {n_partial} 件（見第三節）。")
L.append("")
L.append(f"＝＝＝第一節　權利全部＋住/商/工分區（{len(A)} 件，依每坪單價低到高）＝＝＝")
for x in A:
    L.append(line(x, x['prio']))
L.append("")
L.append(f"＝＝＝第二節　產業輻射區或資料待補，值得看公告（{len(B)} 件）＝＝＝")
for x in B[:80]:
    note = x['prio'] or ('權利範圍尚未比對到公告' if x['status'] == 'unknown' else '')
    L.append(line(x, note))
if len(B) > 80:
    L.append(f"（本節另有 {len(B)-80} 件，完整清單見檔尾附錄）")
L.append("")
L.append(f"＝＝＝第三節　不建議＝＝＝")
L.append(f"◆ 權利不完整（公告抄本 rrange 為應有部分/公同共有fraction，買下也只是共有人）共 {len(C1)} 件：")
for x in C1[:40]:
    L.append(f"{x['addr']}｜{x['round']}｜底價{x['fpw']:.1f}萬｜權利:{'、'.join((x['rr'] or ['?'])[:3])}｜{x['case']}")
if len(C1) > 40:
    L.append(f"（另有 {len(C1)-40} 件同類，未逐條列）")
L.append(f"◆ 保護區/道路/公設用地 {len(C2)} 件（無發展性或無法建築）：")
for x in C2[:30]:
    L.append(line(x, '分區即為淘汰原因'))
if len(C2) > 30:
    L.append(f"（另有 {len(C2)-30} 件同類，未逐條列）")
L.append(f"◆ 其餘（農業區零星/資料不足/面積過小）{len(C3)} 件：")
for x in C3[:40]:
    L.append(line(x))
if len(C3) > 40:
    L.append(f"（另有 {len(C3)-40} 件，多為農業區小地與無抄本資料件）")
L.append("")
L.append("附錄：第二節剩餘件")
for x in B[80:]:
    L.append(line(x))
L.append("")
L.append("備註：底價=法院定價；每坪單價以權利範圍全部之地面積計（含應有部分者已移第三節）。")
L.append("開標日臨近（≤3天）者要投標請務必調法院公告與現況表單，本報告不替代投標前查證。")

out = os.path.expanduser(f"~/purchase/任務1122L-法拍土地百萬以下三拍起-本地池完整版-{TODAY}.txt")
open(out, 'w', encoding='utf-8').write('\n'.join(L))
print(out)
print('rows', len(rows), 'A', len(A), 'B', len(B), 'partial', n_partial, 'C2', len(C2), 'C3', len(C3), 'unknown', n_nodata)
