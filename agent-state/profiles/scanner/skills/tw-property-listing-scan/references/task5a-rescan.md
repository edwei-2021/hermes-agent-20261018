# 任務5A 全量重跑鏈（v6.1 口徑）
觸發＝「任務5A 重新掃描」類口令（需 Ed 口令才跑）。口徑正典 `~/Task5/data/t5a/RESUME.md`；腳本 `~/Task5/scripts/t5a/`；前後用 `runlog.sh` 記帳。本檔記「跑法與驗收」，口徑規則見 RESUME.md 與 SKILL.md 池新鮮度段。

## 跑前強制前置（保護池，漏做＝毀基線）
1. `t5a_scan1113.py` 以 `'w'` 模式開快照檔（`台北市_1113.jsonl`）——**一跑即靜默截斷上一版快照**。先封存：`cp 台北市_1113.jsonl 台北市_1113_snap.bak<日>.jsonl`（池只准更新禁刪）。
2. 基線聯集重算＝`台北市.jsonl` ∪ `台北市_v2.jsonl` ∪ 現行快照之 houseid，寫回 `baseline_pool_1113.json`（舊檔先另存 `.bak<日>.json`）。基線＝歷次掃過的全部 id；不更新基線，diff 會把歷史池整批算成下架嫌疑。

## 執行（單條背景鏈）
```bash
cd ~/Task5/scripts/t5a
{ python3 t5a_scan1113.py && bash chain1113.sh; echo T5A_ALL_DONE rc=$?; } >> ~/Task5/data/t5a/chain<日>.log 2>&1
```
terminal(background=true, notify=true)。實測約 2 小時：掃描 07:0x→08:39（六價格帶 0–3600 萬，firstRow 分頁硬停防洩漏），fetch 三分片並行，主軌（cand→fetch→pick→audit→layout→merge→rules）＋電梯軌（cand5→fetch5→pick5→sub5→audit→sel5→deadfilter）→ cases/cases5（增量，known 鍵沿用）→ PDF（鏈內自行解析 toolchain python 跑 reportlab）。

## 跑後驗收（交付前必查，全在 chain log）
- 三個哨兵：`SCAN1113_DONE total=`、`CHAIN1113_DONE`、`T5A_ALL_DONE rc=0`。
- **逐帶對帳**：各 `BAND_DONE <帶> new= cum=` 比對上一版掃描日誌（`scan1113.log` 之 BAND_DONE 段）——全市量級逐日僅小幅漂移；某帶短收一個量級＝分頁靜默截斷，先重跑該帶再信 downstream。
- **diff 數字解讀**：`基線N 快照M 新增X 下架嫌疑Y 命中前版清單待覆核Z` — 只有 Z（前版報告各章命中）有意義，`t5a_gonecheck` 對 Z 逐件詳情頁存活覆核出 `GONECHECK_DONE alive= dead= unk=`；**可引用為「前版下架」的只有 dead 數**。Y≫Z 是常態（基線含從未入報的池內件），嚴禁把 Y 當「N 件下架」回報。
- 電梯軌 `DEADFILTER_DONE sel5 A→B` = 死件剔除數；`ALL 實價 N 件（本輪 ok/fail）` 的 fail 必查。
- PDF 落 `~/HousePurchase/`；檔名內嵌的是**口徑基線標籤**＋執行日期兩個日期，勿把基線標籤誤讀為過期報告，也勿改名（驗證器依產生器計數 glob）。

## 交付
PDF `MEDIA:` 送請求來源 chat（TG 上傳限速，1MB+ 需註明可能延遲逹到）；回報內容＝快照總數、新增數、**覆核後**下架數（gonecheck dead）、兩軌件數。runlog end 帶這些數字。
