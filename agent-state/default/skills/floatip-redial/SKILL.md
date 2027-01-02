---
name: floatip-redial
description: Use when 撥/重撥 FloatIP1、開機重撥排程、或被591/信義擋要換IP。
version: 1.1.0
author: H
license: MIT
metadata:
  hermes:
    tags: [egress, floatip, systemd]
    related_skills: [egress-rate-control, tw-property-listing-scan]
---

# FloatIP1 撥號∕換IP 操作

## When to Use
要手動撥/斷 FloatIP1、確認開機重撥有掛、或 L0 出口被 591∕信義擋（403/429、無聲拖延、TCP RST）要換 IP 時。

## 出口定案（Ed 12-29 糾正，禁再混為一談）
- **FloatIP1＝浮動型撥號**：每次撥號連線拿到的 IP 都不同（撥號制＝換 IP 手段的根拠）。目前本機 591 主軌跑的**就是 FloatIP1**。
- **固定 IP 220.135.85.69＝另一條獨立的線**，地址永不變，與 FloatIP1 是兩個不同 IP 位址、兩種服務；嚴禁把「FloatIP1」和「220.135.85.69」講成同一個東西（我曾捏出「FloatIP1 固定 IP 220.135.85.69」這種錯誤講法被 Ed 糾正）。**Ed 12-29：暫時不會用到固定 IP，只需知其在、勿混談。**
- egressd 桶名 `b591@local` 的 "local" 是舊名殘留，實務對應目前跑的那條（FloatIP1）；回報出口直接講 FloatIP1／固定 IP 哪一條，勿講「家用 IP」。
- **勿用 WSL 裸 shell 的 curl 反查出口 IP**（NAT∕路由不同會讀到別的 IP 誤判）；判出口以 Windows 側 `rasdial` 連線狀態∕egressd 探測腳本回報的 IP 為準。

## 元件（正典都在 ~/.hermes/scripts/）
- `redial_floatip1.sh`：斷線＋重撥一次；憑證由純值檔 `~/.hermes/secrets/rasdial_floatip1.cred`（第1行用戶名、第2行密碼，mode 600，禁 `KEY=` 寫法——遮罩層只改寫含 `=` 的行）。明文只進 rasdial 行程參數，不落檔∕日誌；驗證只用 len/sha。
- `redial_floatip1_boot.sh` + systemd user unit `hermes-redial-floatip1.service`（enabled、Linger=yes）：每次開機重撥一次（Ed 12-28 令）。boot_id 冪等（marker `~/.hermes/data/.floatip1_redial_bootid`），重試 20×30s，最終失敗→ TG Home DM 告警。日誌 `~/.hermes/data/redial_floatip1_boot.log`。
- `redial_floatip1_once.sh <reason> [dry]`：被擋換 IP「一次」契約（Ed 12-28 准；**Ed 01-02 修：取消 6h 強制冷卻＝獲 Ed 同意即可撥**，頻繁換 IP 仍是指紋風險故逐次須 Ed 令），撥後必比对新舊出口 IP：**同 IP→exit 5「重撥無效」、不報換IP、呼叫端靜音 ≥10 分鐘不準連撥**；再探 591∕信義並回報 Home；雙站仍擋→ exit 4、**立刻回報 Ed 聽指示**（Ed 01-02 令）。state `~/.hermes/data/floatip1_redial_state`。掛點：`newtrack_daily_collect.sh` wrapper 偵測 `paused(403/429)`→重撥→重跑一輪。
- **額度不足要換 IP（Ed 12-31 令）**：任務執行中若當日額度不夠抓完且有被標風險，得先向 Ed 請示、獲准後才可重撥 FloatIP1（新 IP＝新 350/日帳）；未獲准不得自撥。優先序：容量夠就續用原 IP，不要把重撥當常態省额度手段。

## 坑
- 指令行禁把憑證組進變數再外層 cat（會觸發安全閘攔截）；一律走純值檔腳本內部讀取。
- **systemd unit 環境 PATH 無 Windows 路徑→rasdial.exe 找不到，錯誤訊息會被腳本誤報成「用戶名∕密碼問題」（12-28 教訓：unit 內 20 連敗、手動全過）**。rasdial 用絕對路徑 `/mnt/c/Windows/System32/rasdial.exe`（腳本已內建 fallback）；同理任何 Windows exe 在 unit 裡都必給絕對路徑。
- rasdial 輸出是 Big5，終端顯示亂碼屬正常，判定以 rc∕HTTP 探測為準。
- HiNet 短時間內重撥常原樣派回同一 IP（斷線後舊位址還沒回池）——撥號 rc 綠但 IP 沒換＝連線成功、目的未達。**以換 IP 為目的的重撥（額度到頂、被擋解標），成功判準＝出口 IP 真的改變**：同 IP 時日額帳與曝光跟沒撥一樣，**重撥權限契約（Ed 01-02 定版·逐字級）**：①Ed 下令→馬上撥不等任何窗（REDIAL_ED_OK=1，「我叫你撥，你就馬上撥」）②H 自行要撥（額度/被擋觸發）→必先等 10 分鐘±3 分隨機窗才準撥（wd dial_at 排程＋once.sh 罰窗，等舊位址回池降同IP機率）③自行撥抽到同 IP＝失敗（once.sh exit 5＋LOCK 鎖）→上報 Ed、自行重撥全停（REDIAL_ED_OK 解不了鎖），Ed 說可以→REDIAL_ED_APPROVED_SAMEIP=1 **立即撥不再等**。每次撥前撥後必查出口 IP 比對（Ed：不管如何都要檢查）；同 IP 禁繼續使用（鎖中循環不重啟）。（白撥＝燒配額＋回報噪音＋同 IP 繼續撞站＝單IP曝光加倍）。**Ed 01-02 補刀（打屁股案）：重撥回同 IP 當下＝該 IP 立即凍結使用——抓取循環要殺且凍結期內禁被看門狗拉起（stopuse 狀態檔），「同 IP 還傻傻繼續用」＝事故，不是重試選項。**判「線路死不死」才看撥號 rc∕探站，兩個維度勿混。
- **每次重撥務必檢查新舊出口 IP（Ed 01-02：不管如何都要檢查）**：撥前撥後各取一次出口 IP 比對是硬性步驟，沒比對就等于沒撥——今天的同 IP 白撥就是被這檢查抓出來的。解鎖路徑（APPROVED_SAMEIP=1）也不可省這檢查。
- **信義死活判別與黑網症狀（12-31／01-01 實證合併）**：黑網症狀＝無聲拖延（20s 不回 response headers）、TCP RST、**連線逾時（交握層直接丟，curl error 28）**，全程可無 403/429。SINYI 探測死→用與生產同指紋重測（curl_cffi impersonate=chrome）：Chrome 指紋也連線逾時＝**IP 層黑網**，依 once 契約重撥；**591=200 不證明出口無事**（591 放行裸 TLS，黑網可只對信義生效）。黑網可在數小時內生效——同 IP 數分鐘前還抓得到實頁、隨後全黑，判讀探測結果先看時效。雙保護站同异常＋非目標站（ipify）仍通→先重撥再懷疑指紋層；換到新 IP 後同指紋探測立刻 200 實頁＝坐實 IP 層。
- **pip 對 pypi.org 外連可能 TLS 交握逾時（Float IP 出口側）**：改用清華鏡像 `pip install -i https://pypi.tuna.tsinghua.edu.cn/simple <pkg>`；別據 pypi 逾時就判網路全斷（同刻目標站可仍 200）。venv 無 pip 時先 `-m ensurepip`。
- **daily 報告 JSON 的 `transport` 欄＝指紋健康檢查**：`transport: requests`＝egressd 钉死 venv 缺 curl_cffi，Chrome 指紋已靜默降級成裸 requests（撞黑網網的腿必死、collected=0）；補装 curl_cffi（鏡像法同上）後重跑，確認 transport 變成 curl_cffi 才算上陣。

- **斷線瞬間路由退回 LAN＝第二出口漏洞**（01-02 事故：39 分鐘跑了 350 頁透過 220.135.85.69）。出口合法性判定走**黑名單**（Ed 01-02 鐵令）：FloatIP 撥到的 IP 天生任意段，**只要≠已知固定出口（現唯一筆 220.135.85.69）就是合法，一律放行；嚴禁按前綴∕「不像在池內」瞎判，egressd 也不准亂擋**（我 01-02 初版用 118.166.∕111.240. 前綴白名單攔，被 Ed 糾正——ISP 池會變，白名單必誤殺）。只有出口==固定 IP 本身＝FloatIP 斷線退回 LAN→殺抓取循環、等撥回才續；**閘要放在看門狗「循環死了→重啟」之前**，否則殺了又被自己拉起。
- 看門狗∕腳本取子行程 rc 禁在 `cmd | tail -1` 之後讀 `$?`——管道 RC 是最後一段（tail）的，子行程 exit 5 會被讀成 0；先 `OUT=$(cmd 2>&1); RC=$?` 再排版。

## 驗證順序
`systemctl --user start hermes-redial-floatip1.service --wait` → 看 boot log「重撥成功」＋marker；`bash redial_floatip1_once.sh smoke dry` 只探不撥驗探站。
