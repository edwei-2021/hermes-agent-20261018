# kind=2 獨立套房列表：從 __NUXT__ 抽 id；確認分頁與 id 格式
import re, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
r = requests.get('https://rent.591.com.tw/list?region=1&section=3&kind=2&page=1', headers={'User-Agent': UA}, timeout=25)
h = r.text
print('status', r.status_code, 'len', len(h), 'title', re.search(r'<title>([^<]*)', h).group(1))
i = h.find('window.__NUXT__')
seg = h[i:i + 2000] if i >= 0 else ''
print('NUXT head:', seg[:300].replace('\n', ' '))
nums = re.findall(r'(?:houseNo|seq|id)[^0-9]{0,5}(\d{6,8})', h)
print('id-ish', len(nums), nums[:6])
# 找「萬」或「元」清單文字樣本
j = h.find('錦州街')
print('addr CTX:', h[j-150:j+100].replace('\n', ' ') if j > 0 else 'no 錦州街')
