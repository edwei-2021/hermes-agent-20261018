#!/usr/bin/env python3
# 5A法拍群 watchdog v3：第四章標的拍賣狀態追蹤（每日 12:30/19:30，僅變更發 TG 群）
import json, os, re, requests, urllib.parse
D = os.path.expanduser('~/Task5/data/watch_auc5a')
os.makedirs(D, exist_ok=True)
SF = D + '/state.json'
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/129.0'}
XING = 'https://www.xn--889-yz0f900ahupq01a.tw'
TORO = 'https://www.toro591.com/house_info/%E5%8F%B0%E5%8C%97%E5%B8%82/%E4%BF%A1%E7%BE%A9%E5%8D%80/3078/%E5%8F%B0%E5%8C%97%E5%B8%82%E4%BF%A1%E7%BE%A9%E5%8D%80%E6%9D%BE%E5%8B%A4%E8%A1%979%E8%99%9F5%E6%A8%93-8'

TARGETS = [
    ('gong', '皇宮大樓 新生北路三段43號7樓（北院114正160931・三拍11/17）', ('xing', f'{XING}/皇宮大樓法拍屋台北市中山區新生北路三段43號7樓-HH2506086.htm')),
    ('mei', '美妍家 中山北路二段93巷8號5樓之12（執行署115職二102・二拍11/11結果待查）', ('xing', f'{XING}/中正區法拍屋美妍家台北市中山北路二段93巷8號5樓之12法拍屋-HH2506867.htm')),
    ('zhongshanchun', '中山春大樓 撫順街41巷1號3樓之1（北院113甲155635・停拍中）', ('xing', f'{XING}/台北市中山區撫順街41巷1號3樓1-HH2506080.htm')),
    ('diyihua', '第一華廈 林森南路2號6樓之2（一拍115/11/12結果待查）', ('xing', f'{XING}/中正區法拍屋第一華廈林森南路2號6樓之2博愛特區捷運善導寺站-HH2470545.htm')),
    ('hongbao', '紅寶石大廈 林森北路107巷84號5樓之1、之2（執行署115職九106金・一拍11/18）', ('xing', f'{XING}/紅寶石大廈法拍屋台北市中山區林森北路107巷84號5樓之15樓之2-HH2512005.htm')),
    ('xinshijie', '新世界 松勤街9號5樓之8（北院114清40764・二拍拍定2,370萬・591掛1,624萬待核）', ('toro', TORO)),
    ('zhilan', '芝蘭名廈 南京東路五段59巷30弄18號7樓（北院113司執速175210・三拍11/12拍定3,008萬）', ('hi', 'https://www.house-info.com.tw/%E5%8F%B0%E5%8C%97%E6%9D%BE%E5%B1%B1%E6%B3%95%E6%8B%8D%E5%B1%8B%E5%8D%97%E4%BA%AC%E6%9D%B1%E8%B7%AF%E4%BA%94%E6%AE%B559%E5%B7%B730%E5%BC%8418%E8%99%9F7%E6%A8%93-HH2481203.htm')),
    # gelin 歌林超群 8樓之1：11/18 三拍 1,435.2萬破上拍拍定（12組搶標）→ Ed 12-05 指示停追移除（12-14 補齊：本 watchdog 版漏刪，曾造成重複告警）
]

def fetch(url, post=False):
    r = requests.post(url, headers=H, timeout=25) if post else requests.get(url, headers=H, timeout=25)
    r.encoding = r.apparent_encoding
    return r.text

def clean(t):
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t)

def extract(mode, arg):
    if mode == 'xing':
        t = clean(fetch(arg))
        sig = {}
        m = re.search(r'拍次\s*：\s*(\S{1,12})', t)
        if m: sig['round'] = m.group(1)
        m = re.search(r'開標日期\s*[：:]\s*([0-9]{2,4}[/年][0-9]{1,2}[/月][0-9]{1,2}日?)', t)
        if m: sig['date'] = m.group(1)
        if '已停拍' in t: sig['stopped'] = True
        return sig or {'note': 'layout'}
    if mode == 'toro':
        t = clean(fetch(arg))
        sig = {}
        m = re.search(r'拍\s*次[：:\s]*(\S{1,6}拍)', t)
        if m: sig['round'] = m.group(1)
        m = re.search(r'拍賣日期[：:\s]*([0-9]{2,4}[/年][0-9]{1,2}[/月][0-9]{1,2}日?)', t)
        if m: sig['date'] = m.group(1)
        m = re.search(r'執行狀態[：:\s]*(\S{1,6})', t)
        if m: sig['exec'] = m.group(1)
        m = re.search(r'拍定價格\s*[：:\s]*([0-9,萬]+)', t)
        if m: sig['deal'] = m.group(1)
        return sig or {'note': 'layout'}
    if mode == 'hi':
        t = clean(fetch(arg))
        sig = {}
        m = re.search(r'銷售狀態\s*[：:]\s*(\S{1,6})', t)
        if m: sig['status'] = m.group(1)
        m = re.search(r'拍次\s*[：:]\s*(\d+拍)', t)
        if m: sig['round'] = m.group(1)
        m = re.search(r'開標日期\s*[：:]\s*([0-9/年月日]{6,16})', t)
        if m: sig['date'] = m.group(1)
        m = re.search(r'售([0-9,萬]{3,14})元?', t)
        if m: sig['price'] = m.group(1)
        return sig or {'note': 'layout'}
    # serp (DuckDuckGo html)；空結果→回傳 None 訊號不覆蓋舊值
    u = 'https://html.duckduckgo.com/html/?q=' + urllib.parse.quote(arg)
    t = clean(fetch(u, post=True))
    segs = [t[max(0, m.start()-60):m.start()+110].strip() for m in list(re.finditer(r'(底價|拍定|流標|三拍|四拍|承受|標脫|停拍)', t))[:3]]
    s = ' || '.join(segs)[:300]
    return {'serp': s} if s else None

def main():
    old = json.load(open(SF)) if os.path.exists(SF) else None
    new, changes = {}, []
    for key, name, (mode, arg) in TARGETS:
        try:
            sig = extract(mode, arg)
        except Exception as e:
            sig = 'ERROR:' + str(e)[:60]
        if sig is None and old and key in old and old[key]['sig'] != {'serp_pending': True}:  # SERP 空/限流：保留舊訊號
            sig = old[key]['sig']
        if sig is None:
            sig = {'serp_pending': True}
        new[key] = {'name': name, 'sig': sig}
        if old and key in old and old[key].get('sig') != sig and {'serp_pending': True} not in (old[key].get('sig'), sig):
            changes.append((name, old[key].get('sig'), sig))
    first = old is None
    json.dump(new, open(SF, 'w'), ensure_ascii=False, indent=1)
    if first:
        print('【5A法拍群追蹤啟動】第四章 7 标的已建立基線（1108B/1108C 由個別看門狗追蹤；萬象大樓已拍定不列）。每日 12:30/19:30 檢查，僅狀態變更時通知。')
        return
    if changes:
        lines = ['【5A法拍群狀態更新】']
        for name, o, n in changes:
            lines.append(f'▪ {name}\n  舊：{json.dumps(o, ensure_ascii=False)[:160]}\n  新：{json.dumps(n, ensure_ascii=False)[:160]}')
        print('\n'.join(lines))

if __name__ == '__main__':
    main()
