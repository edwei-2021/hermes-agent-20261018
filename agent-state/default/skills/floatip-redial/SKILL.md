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
- `redial_floatip1_once.sh <reason> [dry]`：被擋換 IP「一次」契約（Ed 12-28 准）：全域冷卻 6h（對齊熔斷升檔節奏；頻繁換 IP 本身是指紋風險），撥後探 591∕信義並回報 Home；雙站仍擋→ exit 4、停手轉人工。state `~/.hermes/data/floatip1_redial_state`。掛點：`newtrack_daily_collect.sh` wrapper 偵測 `paused(403/429)`→重撥→重跑一輪。

## 坑
- 指令行禁把憑證組進變數再外層 cat（會觸發安全閘攔截）；一律走純值檔腳本內部讀取。
- **systemd unit 環境 PATH 無 Windows 路徑→rasdial.exe 找不到，錯誤訊息會被腳本誤報成「用戶名∕密碼問題」（12-28 教訓：unit 內 20 連敗、手動全過）**。rasdial 用絕對路徑 `/mnt/c/Windows/System32/rasdial.exe`（腳本已內建 fallback）；同理任何 Windows exe 在 unit 裡都必給絕對路徑。
- rasdial 輸出是 Big5，終端顯示亂碼屬正常，判定以 rc∕HTTP 探測為準。
- HiNet 短時間內重撥常分配同一 IP——IP 沒換不等於撥號失敗；看撥號 rc 而非只比 IP。
- 探測必三同＋Chrome 完整 header（UA 鐵令 Ed 12-28）；腳本內建 probe 已附齊。
- **IP 被標的症狀不只是 403/429（12-31 實證）**：站方**無聲拖延（20s 不回 response headers）**與**TCP RST** 同屬被封。判別法：兩個受保護站同時異常、非目標站（如 ipify）仍通 → 先依 once 契約重撥換 IP，再懷疑客戶端／指紋層；12-31 換 IP 後實測生產 Chrome 與 patchright 皆 200 完整頁，證實瓶頸在 IP 層。

## 驗證順序
`systemctl --user start hermes-redial-floatip1.service --wait` → 看 boot log「重撥成功」＋marker；`bash redial_floatip1_once.sh smoke dry` 只探不撥驗探站。
