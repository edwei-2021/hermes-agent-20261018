# 從列表頁 nav 找出 591 台北市各區 section id
import re
h = open('/tmp/rl.html', encoding='utf-8', errors='ignore').read()
for m in sorted(set(re.findall(r'list\?region=1&amp;section=(\d+)[^"]*"[^>]*>([^<]{2,8})<', h))):
    print(m)
