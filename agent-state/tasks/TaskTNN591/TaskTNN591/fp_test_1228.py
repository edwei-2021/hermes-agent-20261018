# 受控對照：同 IP 同 URL，python-requests 指紋 vs Chrome 指紋（curl_cffi）
import time, json
from curl_cffi import requests as creq

T = int(time.time() * 1000)
U591 = ("https://bff-house.591.com.tw/v3/web/rent/list"
        f"?timestamp={T}&regionid=15&group=0&firstRow=0&page=1&shType=list&sort=1")

# a) 純 Chrome 指紋＋curl_cffi 自動生成的 Chrome 全套頭（不覆寫）
t0 = time.time()
try:
    r = creq.get(U591, impersonate="chrome", timeout=15)
    n = len(json.loads(r.text)["data"]["items"]) if r.status_code == 200 else "-"
    print(f"591 a) pure-chrome-imp: {r.status_code} {time.time()-t0:.1f}s items={n}")
except Exception as e:
    print(f"591 a) FAIL {type(e).__name__} {str(e)[:120]}")

time.sleep(2)
# b) Chrome 指紋＋覆寫 H591 那組頭（生產現行頭）
H591 = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/129.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://rent.591.com.tw",
    "Referer": "https://rent.591.com.tw/",
    "Sec-Fetch-Dest": "empty", "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
}
t0 = time.time()
try:
    r = creq.get(U591, impersonate="chrome", headers=H591, timeout=15)
    print(f"591 b) chrome+H591:   {r.status_code} {time.time()-t0:.1f}s")
except Exception as e:
    print(f"591 b) FAIL {type(e).__name__} {str(e)[:120]}")

time.sleep(2)
# c) 信義：sitemap（curl 最小頭曾 000）
try:
    r = creq.get("https://www.sinyi.com.tw/rent.xml", impersonate="chrome", timeout=15)
    print(f"sinyi rent.xml: {r.status_code} {len(r.content)} bytes")
except Exception as e:
    print(f"sinyi rent.xml FAIL {type(e).__name__} {str(e)[:120]}")
