import json, time, urllib.request, re, html
probe = json.load(open('/home/kevin/Task1127A/data/off_probe.json', encoding='utf-8'))
for r in probe:
    if r.get('page') not in (200, 429):
        continue
    url = 'https://sale.591.com.tw/home/house/detail/2/%s.html' % r['id']
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'})
        h = urllib.request.urlopen(req, timeout=18).read().decode('utf-8', 'ignore')
        m = re.search(r'<title>(.*?)</title>', h, re.S)
        ti = html.unescape(m.group(1)).strip() if m else ''
        # 地址關鍵字是否出現在標題/og
        addr = r.get('addr') or ''
        key_road = re.sub(r'^.*?(?:區|鄉|鎮)', '', addr)
        road = re.match(r'^([^0-9巷弄]+)', key_road)
        road = road.group(1) if road else ''
        alive = bool(road) and (road in ti)
        r['title'] = ti
        r['same_obj'] = 1 if alive else 0
        r['page'] = 200
        print(r['key'], 'alive' if alive else 'REUSED/OTHER', '|', ti[:50], '| road', road)
    except Exception as e:
        print(r['key'], 'ERR', getattr(e, 'code', str(e)[:20]))
    time.sleep(1.2)
json.dump(probe, open('/home/kevin/Task1127A/data/off_probe.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
al = [r for r in probe if r.get('same_obj')]
print('仍為原物件可渲染PDF:', len(al))
