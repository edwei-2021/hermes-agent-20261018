# 出口限速方案比較（2026-12 調研）

| 方案 | 機制 | 優 | 劣 | 判定 |
|---|---|---|---|---|
| A. client 端限速函式庫（requests-ratelimiter / aiolimiter） | 各腳本內建 per-host limiter | 最便宜 | 策略分散、跨任務不相通、改一處漏一處 | 否決為主案（補釘式） |
| B. 自建 asyncio 轉發代理（單出口閘道） | per-domain token bucket＋併發＋jitter＋斷路器（N 次封鎖→open→半開探測），狀態持久化 | 政策單一；HTTPS 靠 CONNECT SNI 可分桶（免 TLS 攔截） | **致命傷：CONNECT 只數得到連線數，隧道內請求數不可數（H1 keep-alive/H2 多工）→ 請求級限速做不準**；不 MITM 看不到回應碼/Retry-After | ~~首選主幹~~ 降級：僅隧道級粗控可用（後經 RFC 9110 §9.3.6 審查確認） |
| G. 領證制 admission control（egressd） | client 做事前經本地 UDS 向 daemon acquire/complete，daemon 只管令牌桶/狀態機/記帳（SQLite），不碰流量；http_attempt 與 browser_job 兩單位 | 請求級計數準確（client 知道每次嘗試）；無 TLS 攔截合规疑慮； Retry-After 由 client 回報；可跨任務共用一桶 | 僅 L1 自願式（同 UID 可繞過）；每個 client 要寫 adapter；瀏覽器內部請求仍不可數（工作級單位） | **現行主幹**（承 ATB 客戶端協調同脈） |
| C. mitmproxy＋addon | request hook 滑動視窗限速，官方有 per-domain rate-limit addon 範例（docs.mitmproxy.org/stable/addons/examples/） | 成熟；完整 HTTPS 可見性（Retry-After、狀態碼、可內建快取） | 要佈 CA 信任（chromium＋python 兩端）、單 Python 程序對大流量偏慢 | 適合當觀察/除錯工具或需要讀回應時的選裝件 |
| D. Squid delay pools | delay_class 1–5、ACL 分組（wiki.squid-cache.org/Features/DelayPools） | 老牌 C 實作、內建 GET 快取白撿 | 桶＝位元組制非請求數制、per-domain 靠 regex、無法動態斷路器 | 只當快取層，不當請求閘 |
| E. tc/netem（kernel） | tbf/htb 令牌桶在封包層 | 防單一流 starving 頻寬 | 429 是請求數制，爬蟲位元組極小→錯層；netem 延遲全站一起變慢不可控 | 否決 |
| F. IP 輪換／住宅代理（mitmproxy upstream 輪換） | 換出口 IP | 技術可行 | 「繞過」非「遵守」，ToS 灰色 | 凍結，Ed 拍板才動 |

## 必配禮貌層（不論選哪個）
- honor Retry-After；指數退避＋jitter；per-domain 併發=1（高價值站）；條件式請求（ETag/If-Modified-Since）＋本地快取；robots 閘道照 housedb-pipeline。
- arXiv 2510.04516（ATB/AATB）：客戶端協同 token bucket 相比純指數退避最多減 97.3% 429 → 佐證「事前閘」優於「事後補」。

## 演進順序（提案版）
1. 先只接最大痛點（housedb＋591 scanner）→ 2. 試跑一週驗證零非自願封鎖 → 3. 逐域擴大；4.（可選）疊 GET 快取層（D 或 httpx cachecontrol）；5. 既有各腳本冷卻邏輯收編進 policy 檔，刪第二套實作。

## 等待∕慢的歸因：閘門層 vs 指紋層（換裝前先分層）
- 稽核帳長 `waited_ms`／`decision=rate_exhausted` ＝**客戶端令桶排隊**（≈min_gap＋jitter），與站端無關——換瀏覽器∕指紋層一點都減不了排隊（等的是自己的 rate，不是站的臉）。等待籌碼只有：rate∕burst∕gap∕jitter∕daily∕換 IP。
- **指紋層升級（stealth∕patchright 級）啟動條件寫死**：乾淨 IP＋人類化行為下仍見 403∕429∕200 空殼，才懷疑指紋層；無證據不換裝——stealth 瀏覽器實測 wall time 比裸 httpx 高約七成（渲染＋子資源），是後備武器不是日常。
- 判「可用與否」用同機同 IP 同桶雙探針對測（各 3–5 發、交替跑），不同出口∕時段不互比。
