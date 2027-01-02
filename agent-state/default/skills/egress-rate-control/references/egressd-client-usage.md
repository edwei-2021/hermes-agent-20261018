# egressd 抓取腿標準接法（hermes-egressd 政策閘道）

## 客戶端接法（勿繞閘道）
- 實例：`EgressClient("/run/user/1000/hermes-egressd/egressd.sock", default_trace_id="<案號>-<腿名>", egress=eg)`，其中 `eg`＝實際出口 IP 探測（`https://api.ipify.org?format=json`，備援 `https://ifconfig.me/ip`）。dynamic 出口桶**必須宣告實際 IP**——未宣告帳務落 `@local`，每 IP 額度制整條失效。
- 發出請求只用 `c.get(url, headers=HDRS, timeout_s=30.0)`：客戶端自己 acquire/release、計帳、限速。**不要**自己 `c.acquire()+curl_cffi 直連`——跳過計帳與域名閘。
- 表頭三同（UA/Accept/Accept-Language/Sec-Fetch/Sec-Ch-Ua Chrome 全套）在 headers 自帶；裸 UA＝事故。

## 域名冊拒絕（no_bucket_map）
- 請求前 `_gate` 查域名冊（policy/buckets.yaml 域名映射），不在冊的域直接 `EgressPolicy` 拒發——常見於列表自帶的**短域名/連結域**（如 sinyi.in）。
- 解法＝把 URL 重組回在冊的正式網域（例：`www.sinyi.com.tw/buy/house/{houseNo}`）；改域名冊加短域是政策動作，需 Ed 准。

## daily_budget（每 IP 額度到線）
- 觸發時請求端收到 deny／日誌出現 `daily_budget` → 處方＝重撥換 IP 開新帳（Redial 見 floatip-redial skill），循環端短睡等看門狗完成重撥後續抓，不中斷、不繞道。
- 看門狗快速路：tail 各抓取腿 log 見 `daily_budget` 且仍有待抓 → 立即重撥＋清無進展計時。

## 新腿 checklist
1. 域名在冊？（查 buckets.yaml 域名映射；短域先重組）2. 桶參數抄 policy 現值，勿在腳本內自定速率。3. 宣告 egress IP。4. trace_id 帶案號。5. 單發煙測 200＋實頁內容再上全量。
