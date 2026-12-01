# 看重導後 detail 頁實際內容（是否仍展示價格/已下架文案）
import re, requests, time
ids = ['20948460', '21006331', '20991902']
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
for i in ids:
    r = requests.get(f'https://m.591.com.tw/v2/sale/{i}', headers=H, timeout=25)
    t = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>', ' ', r.text)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    hit = [k for k in ('下架', '售出', '不存在', '萬', '物件') if k in t]
    print('==', i, r.status_code, '關鍵詞:', hit)
    print(t[:260])
    time.sleep(2)
