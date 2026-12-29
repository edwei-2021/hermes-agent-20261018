# FloatIP1（PPPoE 浮動 IP）重撥契約

本機 Windows rasdial 電話簿条目 `FloatIP1`（Hinet 浮動 IP）。重撥＝斷線再撥，出口 IP 必換。Ed 12-28 定案兩條常態政策：**①每次開機重撥一次；②被 591∕信義攔住可重撥換 IP 一次，再擋轉人工。**

## 組件地圖（正典路徑）
| 件 | 路徑 | 角色 |
|---|---|---|
| 撥號器（唯一） | `~/.hermes/scripts/redial_floatip1.sh` | 讀憑證→`rasdial.exe FloatIP1` 斷+撥；明文只進行程參數，不落檔∕日誌；成功印新出口 IP |
| 開機重撥 | `~/.hermes/scripts/redial_floatip1_boot.sh` ← unit `~/.config/systemd/user/hermes-redial-floatip1.service`（user 級，已 enable＋linger） | boot_id 冪等（marker `~/.hermes/data/.floatip1_redial_bootid`，同開機期重複 start 不重撥）；重試 20×30s 等 Windows 端就緒；最終失敗→TG Home DM 告警；日誌 `~/.hermes/data/redial_floatip1_boot.log` |
| 被擋重撥（配額制） | `~/.hermes/scripts/redial_floatip1_once.sh <reason> [dry]` | 撥一次＋探兩站＋回報 Home；狀態 `~/.hermes/data/floatip1_redial_state`；冷卻 6h（＝熔斷升檔 6→12→24h 同基，一次擋不住＝不是換 IP 能解）；冷卻內呼叫 exit 3、撥後雙站仍擋 exit 4（都轉人工，不再撥）；dry＝只探不撥不動配額 |
| 掛點 | `~/.hermes/scripts/newtrack_daily_collect.sh` wrapper | cron_daily 非零且輸出含 `paused(403/429)`∕`http_403`∕`http_429` → 叫 once.sh → 成功才重跑一輪 |

## 憑證紀律（撥號類通用）
- 純值檔 `~/.hermes/secrets/rasdial_floatip1.cred`：第 1 行用戶名、第 2 行密碼，**不寫 `KEY=` 形式**——遮罩層會把含 `=` 的檔內行改寫成 `***`，純值 positional 不被改寫。
- 建檔∕改檔後必 `chmod 600`（Ed 手寫常落成 664）。
- 驗證只用 len∕sha∕欄位数，禁 cat 內容進任何輸出。
- **密鑰值絕不出現在 terminal 指令行**（含 `VAR=$(sed -n 2p cred)` 式賦值）——密鑰掃描閘會整條封鎖指令並凍結等核准；要測撥號就呼叫紅內建讀檔的腳本，不要在 shell 裡展開。
- `~/.hermes/secrets/` 不在 GitHub 狀態備份範圍（skills/cron/tasks 才進），天然不外洩。

## 撥號器實作坑
- **rasdial 錯誤文字必落日誌**：`rasdial … >/dev/null 2>&1` 只留「撥號失敗」無從歸因；rasdial 的 stderr 是系統訊息（不含密鑰），捕獲後除錯行只寫錯誤碼∕訊息。
- **撥號失敗但出口 IP 未變 ⇒ 連線還在、斷線∕重撥被拒**（出口探測仍是舊 IP＝既有 session 未斷）。常見因：該 session 是 Windows GUI 端撥的，WSL 內 rasdial 斷不掉別人 session；先確認誰撥的，別急著懷疑憑證。
- 撥後探站∕探 IP 用 Chrome 完整頭（鐵令），出口 IP 用兩家獨立 echo（ipify＋ipinfo）交叉驗證。
- 換 IP 後站方視為全新身分 → 接「新出口 IP 暖身協議」（單頁測標→3~5 頁→全綠放量），不得直接全量。
- **驗 on-demand unit 勿用 `systemctl --user start --wait`**：unit 的 TimeoutStartSec 可長於前景工具逾時——前景逾時≠unit 失敗（unit 還在重試），正解＝`start`（不帶 --wait）＋輪詢 `systemctl --user status`∕journal 取終態。boot marker 只在成功時寫入，失敗後重 start 自然再試，勿清 marker、勿加開關。

## 未定案（勿當作已解）
- 2026-12-28 夜：unit 實測時 rasdial 連續拒絕斷＋重撥（憑證半小時前才成功撥通過），診斷被指令閘攔截、未收斂即收工。下次接手先查：①rasdial 錯誤碼（需先照上項把錯誤落日誌）②該連線是 GUI 或 WSL 撥的③unit 目前 enabled、開機重撥鏈已就緒屬實測。
