# 找 6/8/9/10/11/12 section 名稱 + 驗證 kind=3
import re, requests, time
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
for sid in (6, 8, 9, 10, 11, 12):
    try:
        r = requests.get(f'https://rent.591.com.tw/list?region=1&section={sid}&page=1', headers={'User-Agent': UA}, timeout=20)
        t = re.search(r'<title>([^<]*)', r.text)
        print(sid, t.group(1) if t else r.status_code)
    except Exception as e:
        print(sid, 'ERR', str(e)[:40])
    time.sleep(0.5)
for k in (3, 4):
    r = requests.get(f'https://rent.591.com.tw/list?region=1&section=3&kind={k}&page=1', headers={'User-Agent': UA}, timeout=20)
    t = re.search(r'<title>([^<]*)', r.text)
    print('kind', k, t.group(1) if t else r.status_code, len(r.text))
