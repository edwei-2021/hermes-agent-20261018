# 任務3E：正常銷售透天 candidate 詳情頁正典覆寫（lat/lng + hid_area + 掛牌標題）
import json, os, re, time, subprocess, html as H

B = os.path.expanduser('~/Task3/data/e3e')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
cand = json.load(open(B + '/house_cand.json'))
out = {}
for i, r in enumerate(cand):
    url = f"https://sale.591.com.tw/home/house/detail/2/{r['houseid']}.html"
    try:
        h = subprocess.run(['curl', '-sS', '-A', UA, '--max-time', '20', url],
                           capture_output=True, timeout=25).stdout.decode('utf-8', 'ignore')
    except Exception:
        h = ''
    rec = dict(r)
    rec['url'] = url
    m = re.search(r'id="hid_area" value="([0-9.]+)"', h)
    rec['ping'] = float(m.group(1)) if m else None
    m = re.search(r'"latitude":([0-9.]+),"longitude":([0-9.]+)', h)
    rec['lat'] = float(m.group(1)) if m else None
    rec['lng'] = float(m.group(2)) if m else None
    m = re.search(r'<title>([^<]*)', h)
    rec['title'] = H.unescape(H.unescape((m.group(1) if m else '')).replace(' - 591售屋網', '')) if m else rec['title']
    rec['off'] = 1 if ('此物件已下架' in h or '頁面不存在' in h or len(h) < 20000) else 0
    m = re.search(r'(繳地租|地上權|土地租賃|僅建物|只售建物)', h)
    rec['landnote'] = m.group(1) if m else ''
    out[str(r['houseid'])] = rec
    if (i + 1) % 20 == 0:
        json.dump(out, open(B + '/house_detail.json', 'w'), ensure_ascii=False)
        print('done', i + 1, flush=True)
    time.sleep(0.55)
json.dump(out, open(B + '/house_detail.json', 'w'), ensure_ascii=False)
ok = sum(1 for v in out.values() if v.get('lat') and v.get('ping'))
print('FINAL', len(out), 'lat+ping ok', ok)
