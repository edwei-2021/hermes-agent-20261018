# 591 手機中繼（Task1222A）交件規格 v1

## 為什麼（因果鏈）
1. 12-22 家用 IP 單日 495 頁→16:16 被 591 標記；單 IP 安全線定案 250 頁/日。
2. 手機 4G/5G＝另一支出口 IP ⇒ 獨立額度，可分流出售掛列表頁，家用 IP 壓力減半。
3. 被標是「行為量」觸發，非裝置觸發 ⇒ 手機端必須套用**同一套 b591 紅線**自治理
   （政策正典：hermes-egressd/policy/buckets.yaml b591；手機端逐字內嵌常數）。

## 紅線（手機端內建，勿放寬）
| 常數 | 值 | 推導 |
|---|---|---|
| DAILY_CAP | 250 頁/日 | 單 IP 安全線（12-22 實證 495→被標、~200/日無事） |
| DAILY_TARGET | 220 頁/日 | Ed 門檻 ≥200 ＋ 30 重試餘裕 |
| MIN_INTERVAL | 20s＋抖動 | 每分 3 頁（60/3），burst 3 |
| 熔斷 | 6→12→24→48h | 403/401/409/429/結構異常；到頂停手等人工 |
| 範圍 | 台北市全價帶售掛列表（type=2） | regionid=1；与 t03_591 同形制 |

合規註記（Ed 12-22 知情決定）：以第二出口 IP 分流被標記後的額度，屬灰色地帶
升級行為，Ed 提案並核准；紅線與不碰驗證碼牆為硬條件。

## 交件契約
檔名：`591sale-<device>-<UTC YYYYMMDDTHHMMSSZ>.jsonl.gz`
- 第 1 行 metadata：`{"kind":"batch-meta","device":...,"ts_utc":...,"source":
  "591-sale-taipei-all","rows":N,"pages":N,"egress":"mobile","schema":"t03-591-row-v1"}`
- 其後每行一筆掛牌列，欄位與 core `adapters.rows_sale_591` **逐字一致**
  （pk/tx_kind/photo/prop_form/title/price/unit_price/town/street/address/
  ping/floor/houseage/community_name/posttime/url/city）。改欄位＝兩邊同 PR。
- 通道：TG bot sendDocument → 群 -1004465846558（bot 已是群管理員）。
- 單檔上限：TG 20MB；220 頁約 6 千列，gz 後 1–3 MB，餘裕充足。

## 入庫
- 池：`t03_591phone`（raw 全量池，不加 geo/比率預篩＝Ed 11-07 池紀律；
  1127A 半徑口徑在報告層套）。
- 收件：`scripts/receive_phone_drop.py`（egressd venv python）。附件落地路徑待
  第一筆真檔確認後掛 cron。
- 對帳：同 pk 與 t03_591（本機池）比對在查詢層做，池間不互抄。

## 失敗路徑
- 手機熔斷中：整輪不出手、不交件；隔日 cron 自然重試。
- 交件失敗：檔留手機 OUT 目錄，`python phone_591_sale.py deliver` 補交。
- 收件驗證失敗：檔留原位、FAIL 明細回報，不入庫不污染池。

## 風險與界線
- bot token 存手機端純值檔（chmod 600，勿入任何同步/聊天）；外流＝bot 被冒用，
  BotFather revoke 即可，手機端立即失效。
- 手機端不经 egressd（L0 在手機物理上不可達），以內嵌常數＋熔斷自治；
  本機對帳發現超額（pages>250 或速率異常）→ 通知 Ed 停手機任務。
