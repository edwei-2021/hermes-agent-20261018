# 看 kind=2 列表 NUXT payload 是否含 price/ping/座標（免去詳情抓取）
import re, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
r = requests.get('https://rent.591.com.tw/list?region=1&section=3&kind=2&page=1', headers={'User-Agent': UA}, timeout=25)
h = r.text
i = h.find('"houseNo"')
print('first houseNo at', i)
print(repr(h[i-120:i + 700]))
