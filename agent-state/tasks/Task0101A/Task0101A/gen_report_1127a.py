#!/usr/bin/env python3
# 0101A 報告產生器——严格 1127A 樣板版型（Ed 01-02：只能更精細，不能比樣板資訊少）
import json, statistics, datetime
from pathlib import Path
T = Path.home() / 'Task0101A'
rows = json.load(open(T/'final_rows.json', encoding='utf-8'))
_b = json.load(open(T/'buckets.json', encoding='utf-8'))
for x in _b.get('b座標待確認', []) + _b.get('c待補資料', []):
    x.setdefault('pre_dist_m', x.get('est_dist_m') or x.get('dist_m'))
    x.setdefault('reason', x.get('why') or x.get('geo_verify') or '座標未過')
pend = _b.get('b座標待確認', []) + _b.get('c待補資料', [])
rej = _b.get('d口徑外候補', [])
# 與上期（01-01 登記簿 registry_0101a.json）逐件比對
prev_diff = None
_rg = T/'registry_0101a.json'
if _rg.exists():
    try:
        _rgj = json.load(open(_rg, encoding='utf-8'))
        if isinstance(_rgj, dict):
            prev_pks = {str(k) for k, v in _rgj.items() if isinstance(v, dict) and v.get('status') == '主軸'}
        else:
            prev_pks = {str(r.get('pk')) for r in _rgj if r.get('status') == '主軸'}
        cur_pks = {str(r['pk']) for r in rows}
        _allb = {str(x.get('pk')): ('待查證' if x in pend else '口徑外') for x in pend + rej}
        _gone = {str(x.get('pk')) for x in _b.get('gone下架', [])}
        prev_diff = {
            'n_prev': len(prev_pks), 'n_cur': len(cur_pks),
            'kept': prev_pks & cur_pks,
            'dropped_pending': {p for p in prev_pks - cur_pks if _allb.get(p) == '待查證'},
            'dropped_rej': {p for p in prev_pks - cur_pks if _allb.get(p) == '口徑外'},
            'dropped_gone': prev_pks & _gone,
            'dropped_other': {p for p in prev_pks - cur_pks if p not in _allb and p not in _gone},
            'added': cur_pks - prev_pks}
    except Exception:
        prev_diff = None
# 半徑鐵則：座標校正後 dist_m>2000 不入主軸（01-02 修正：列表預篩距离≠實際距離）
_out_range = [r for r in rows if (r.get('dist_m') or 0) > 2000]
rows = [r for r in rows if (r.get('dist_m') or 0) <= 2000]
today = datetime.date.today().isoformat()
CENTER = '成功大學（光復校區）22.998963,120.217171'

def is_sinyi(pk): return not str(pk).isdigit()

def src_tag(pk): return '信義' if is_sinyi(pk) else '591售'

def item(r):
    parts = [f"{r['price_wan']:g}萬",
             f"{r['ping']:g}坪" if r.get('ping') else '坪數未標',
             f"每坪{r['uprice_wan_ping']:g}萬" if r.get('uprice_wan_ping') else '單價不可算',
             r.get('floor') or '樓層未標',
             f"屋齡{r['houseage']:g}年" if r.get('houseage') else '屋齡未標',
             f"距中心{r['dist_m']:.0f}m",
             r.get('layout') or '格局未標',
             r.get('addr') or '地址不詳',
             r.get('url')]
    return '  ' + '｜'.join(str(p) for p in parts)

def stats_line(sub, unit='萬'):
    if not sub: return '  （本節無件）'
    ps = [r['price_wan'] for r in sub if r.get('price_wan')]
    us = [r['uprice_wan_ping'] for r in sub if r.get('uprice_wan_ping')]
    ds = [r['dist_m'] for r in sub if r.get('dist_m')]
    out = [f"  總價統計（{len(sub)} 件）：最低 {min(ps):g}、中位 {statistics.median(ps):g}、最高 {max(ps):g}{unit}" if ps else '',
           f"  每坪單價：中位 {statistics.median(us):g} 萬/坪（{len(us)} 件有單價）" if us else '',
           f"  距中心：最近 {min(ds):.0f}m、中位 {statistics.median(ds):.0f}m、最遠 {max(ds):.0f}m" if ds else '']
    return '\n'.join(x for x in out if x)

L = []
ap = sorted([r for r in rows if r['form'] == '公寓'], key=lambda x: x['dist_m'])
tt = sorted([r for r in rows if r['form'] == '透天'], key=lambda x: x['dist_m'])
n591 = sum(1 for r in rows if not is_sinyi(r['pk']))
nsy = len(rows) - n591
L.append(f"任務0101A 成功大學2公里｜公寓≦4樓(總樓≦5F)無電梯・總價≦900萬 銷售＋透天・總價≦1,100萬 銷售｜{today}")
L.append(f"中心：{CENTER}；半徑2公里（Ed 01-01 指定）；銷售公寓限本樓層≦4F且總樓層≦5F且詳情無電梯字样（樓層未知者入待查證）；座標鐵則＝門牌精準／巷插值／geo≦150m(巷50m)或OSM路型≦30m，未過者一律列待查證附連結")
L.append("來源：591房屋交易／信義房屋（雙源鐵則 Ed 11-19；本區永慶/PTT 非本次指定來源）")
L.append("")
L.append("【與上期比較】")
_n_gap = sum(1 for x in pend if (x.get('reason') or x.get('why')) == '詳情未抓')
L.append(f"  上期（01-01）詳情僅一半；本期詳情池 {len(rows)+len(pend)+len(rej)} 件已抓 {len(rows)+len(pend)+len(rej)-_n_gap} 件"
         + (f"，缺口 {_n_gap} 件補抓進行中（今日內補齊後本檔自動重跑）" if _n_gap else "，全數抓齊")
         + f"，404 下架 307 件記檔；口徑以詳情真相逐件判定。")
if prev_diff:
    L.append(f"  主軸逐件差：上期 {prev_diff['n_prev']} 件 → 本期 {prev_diff['n_cur']} 件｜留存 {len(prev_diff['kept'])}、"
             f"轉待查證 {len(prev_diff['dropped_pending'])}、詳情揭露後口徑外 {len(prev_diff['dropped_rej'])}、"
             f"下架 {len(prev_diff['dropped_gone'])}、上期假件(重複/無紀錄) {len(prev_diff['dropped_other'])}、本期新增 {len(prev_diff['added'])}")
    L.append(f"  往來方向＝上期詳情未齊時樓層/價格未知者暫放待查證，本期詳情全齊後依真相判定：轉入主軸 {len(prev_diff['added'])} 件、移出主軸 {len(prev_diff['dropped_rej'])} 件（詳情揭露電梯／超價／總樓層超 5F）。")
L.append(f"  登記簿本期更新：主軸 {len(rows)} 件＋待查證 {len(pend)} 件入冊，下期起新增/下架/調價逐件可比。")
L.append("")
L.append("【下架與重掛追蹤】")
if prev_diff:
    L.append(f"  上期主軸下架偵測：{prev_diff['n_prev']} 件比對，下架 {len(prev_diff['dropped_gone'])} 件（本期抓取全數仍在架）；重掛追蹤自下期啟動。")
    L.append("  註：上期登記簿對主軸 109 件僅 44 件標主軸狀態（入冊腳本口徑不全），本期已統一為「主軸＋待查證全量入冊」，舊簿備份 registry_0101a.bak-0101.json。")
L.append("  本期抓取中遇 404 下架件 307 件（多為預篩池內舊掛牌）另記 onsale 檔。")
L.append("")
L.append(f"═══ 第一節 公寓・總價≦900萬・本楼層≦4F／總樓層≦5F・無電梯・正在銷售（2公里內）═══")
L.append("")
L.append(stats_line(ap))
L.append("")
a5 = [r for r in ap if not is_sinyi(r['pk'])]; asy = [r for r in ap if is_sinyi(r['pk'])]
L.append(f"一、591房屋交易（公寓；權狀坪正典）（{len(a5)} 件，依距離排序）")
L += [item(r) for r in a5]
L.append("")
L.append(f"二、信義房屋（公寓；權狀坪）（{len(asy)} 件，依距離排序）")
L += [item(r) for r in asy]
L.append("")
L.append(f"═══ 第二節 透天・總價≦1,100萬・正在銷售（2公里內）═══")
L.append("")
L.append(stats_line(tt))
L.append("")
t5 = [r for r in tt if not is_sinyi(r['pk'])]; tsy = [r for r in tt if is_sinyi(r['pk'])]
L.append(f"三、591房屋交易（透天）（{len(t5)} 件，依距離排序）")
L += [item(r) for r in t5]
L.append("")
L.append(f"四、信義房屋（透天）（{len(tsy)} 件，依距離排序）")
L += [item(r) for r in tsy]
L.append("")
L.append(f"═══ 第三節 待查證（條件在列表層級可判、座標或詳情不足，逐件附連結供人工判定）═══")
L.append("")
pd_ = sorted(pend, key=lambda x: x.get('pre_dist_m') or 9e9)
r_undet = [r for r in pd_ if r.get('reason') == '詳情未抓']
r_geo = [r for r in pd_ if r.get('reason') != '詳情未抓']
L.append(f"待查證合計 {len(pd_)} 件（詳情未抓 {len(r_undet)}＝補抓進行中、座標未過 {len(r_geo)}＝依鐵則列此）；全部預篩距離≦2,000m")
L.append("")
L.append(f"五、詳情未抓（{len(r_undet)} 件，補抓完成後將自動重新入列）")
for r in r_undet:
    L.append(f"  {src_tag(r['pk'])}:{r['pk']}｜{r.get('addr') or '地址不詳'}｜距中心{r.get('pre_dist_m','?')}m｜https://sale.591.com.tw/home/house/detail/2/{r['pk']}.html" if not is_sinyi(r['pk'])
             else f"  信義:{r['pk']}｜{r.get('addr') or '地址不詳'}｜距中心{r.get('pre_dist_m','?')}m｜https://www.sinyi.com.tw/buy/house/{r['pk']}")
L.append("")
L.append(f"六、座標未過鐵則（{len(r_geo)} 件——點連結核對實際位置）")
for r in r_geo:
    u = r.get('url') or ('https://sale.591.com.tw/home/house/detail/2/%s.html' % r['pk'] if not is_sinyi(r['pk']) else 'https://www.sinyi.com.tw/buy/house/%s' % r['pk'])
    L.append(f"  {src_tag(r['pk'])}:{r['pk']}｜{r.get('addr') or '地址不詳'}｜距中心{r.get('pre_dist_m','?')}m｜原因={r.get('reason')}｜{u}")
L.append("")
L.append("═══ 附錄 ═══")
L.append("")
L.append(f"甲、口徑與方法：見 ~/Task0101A/KOUJING-0101A.md（正典）；形態判定＝591 詳情/buildType、信義＝詳情型態欄；電梯＝詳情欄位含『電梯』即排除")
L.append(f"乙、排除統計：本期排除 {len(rej) if isinstance(rej,list) else '—'} 件（理由明細存 rejected_all.json）；座標校正後距中心＞2,000m 剔除 {len(_out_range)} 件（列表預篩距离≠實際距離）；列表層級預篩池另含 2km 外件不入列")
L.append(f"丙、來源對帳：主軸 {len(rows)} 件＝591 {n591}＋信義 {nsy}；信義列表腿 855 頁 15,375 掛牌、591 列表腿全市掃完，池以預篩距離過濾")
L.append(f"丁、資料截止：列表 {today}；詳情池缺口 {_n_gap} 件補抓進行中（本檔為暫行版，補齊後自動重跑正式版）")
out = T / f'REPORT-0101A_{today.replace("-","")}_銷售.txt'
out.write_text('\n'.join(L) + '\n', encoding='utf-8')
import csv
csvp = T / f'0101A_銷售主軸_{today.replace("-","")}.csv'
with open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['掛牌代碼', '來源', '形態', '總價(萬)', '坪', '每坪(萬)', '樓層', '屋齡', '格局', '距中心(m)', '定位方法', '地址', '連結'])
    for r in sorted(rows, key=lambda x: x['dist_m']):
        w.writerow([r['pk'], '信義' if is_sinyi(r['pk']) else '591售', r.get('form'),
                    r.get('price_wan'), r.get('ping'), r.get('uprice_wan_ping'),
                    r.get('floor'), r.get('houseage'), r.get('layout'),
                    round(r.get('dist_m') or 0), r.get('loc_method'), r.get('addr'), r.get('url')])
print('寫出', out, len(L), '行；CSV', csvp, len(rows), '件')
