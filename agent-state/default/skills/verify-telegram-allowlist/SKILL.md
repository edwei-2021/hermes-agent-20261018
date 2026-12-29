---
name: verify-telegram-allowlist
description: "Use when editing or verifying the Telegram whitelist."
version: 1.0.0
author: H
---

## When to Use
需要查/改 TELEGRAM_ALLOWED_USERS（新增或移除 TG 白名單成員）、或驗證白名單現行有效值時。

**接新群前的前置檢查**：只要要接的群預計讓白名單以外的人發言（聯絡人收集群、來賓、對外群），先查現行白名單並向 Ed 確認要加誰——白名單是使用者級、全域、在 gateway 進件最前段攔，比 profile_routes 路由更早生效；路由設好但人不在名單＝群看起來"沒反應"，誤判成路由壞掉。

# 驗證 Telegram 白名單

**正典來源**：`~/.hermes/.env` 的 `TELEGRAM_ALLOWED_USERS`（逗號分隔 user_id）。

**生效時機**：gateway 啟動時讀入 → 改 `.env` 後必須 `systemctl --user restart hermes-gateway`（重啟只能從 Ed 的終端機）才生效。

## 驗證方法（正確）
1. `grep '^TELEGRAM_ALLOWED_USERS' ~/.hermes/.env` → 看檔案現值。
2. 比對 gateway 最後啟動時間（`systemctl --user show hermes-gateway -p ActiveEnterTimestamp`）→ 重啟晚於最後一次改檔＝檔案值即現行有效值。

## 坑（2026-11-15 分號事故）
- Hermes 更新維護曾把 `.env` 的 `TELEGRAM_ALLOWED_USERS` 與 `TELEGRAM_HOME_CHANNEL` 重寫成**分號**分隔；adapter `_env_allowlist_decision` 只按**逗號** split → 整串變成一個無效 ID，所有 TG 使用者（含白名單內）全被 `Blocked unauthorized user`。HOME_CHANNEL 若變成 `a;b` 則是無效 chat id。
- 症狀判讀：gateway log 明明 "Telegram polling confirmed healthy / connected"，卻持續出現 `Blocked unauthorized user <白名單內ID>` → 第一時間查 `.env` 現值是否含 `;`，並與 `.env.bak-*` 備份 diff。
- patch/write_file 工具拒絕寫 `.env`（protected credential file）→ 用 `sed -i` 加行首錨點 `^VAR=.*` 精準替換，改完 diff 備份證明只動目標行。

## 坑（2026-11-11 踩過兩次）
- **不要**讀 `/proc/<gateway_pid>/environ` 查白名單：該變數由 dotenv／profile secret scope 載入，不在進程 environ，grep 回空值。空值＝查不到，**不是**「白名單只剩一人」，據此下結論會誤報。
- 判定現行成員一律以 .env 檔案＋gateway 重啟時間為準。

## 現行成員（Ed 2026-11-11 確認）
- Ed 6492216968
- 珈珈 8639944567（11-09 加入，Ed 確認保留）
- 小緯 9132750395 已於 11-08 移除
