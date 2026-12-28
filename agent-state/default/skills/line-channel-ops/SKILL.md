---
name: line-channel-ops
description: "Use when LINE 回覆、新群准入、群紀錄，或使用者回報沒收到訊息。"
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [line, messaging, governance, delivery]
    related_skills: [verify-telegram-allowlist]
---

# LINE 通道運作（回覆時效、群准入、紀錄、投遞除錯）

## When to Use
- 在 LINE 上回覆、需要決定多長/何時回時。
- 有人把 H 拉進新的 LINE 群組、或要在群組裡說話/記錄時。
- 使用者回報「沒收到／沒回／傻住」等投遞疑似異常時。

## 回覆時效（永遠第一優先）
- LINE 的 replyToken 時效很短（約一分鐘）：一輪回覆產生太久，系統改走主動推送送出；推送若額度被擋，使用者看到的就是完全靜默——其實有回，只是送不出去。
- 因此在 LINE 上先短快回、慢的查證放回覆之後；需要大量工具查證的回合，先發一句短回執。
- 使用者發「有看到嗎／睡著了？／怎麼傻住」＝先懷疑投遞斷了。先用最短的回覆確認通道（該則不帶工具呼叫），再查通道日誌。

## 新群准入閘門（Ed 常設規則，任何人適用）
- 任何人（不限 Ed）把 H 加入新的 LINE 群組 → 一律先在 DM 回報 Ed，取得同意前對該群完全靜默；Ed 明確准了才在該群說話。
- 獲准的群必須記錄交流內容，每群一檔逐日 append：~/LineGroups/<chat_id>_<群名>.md，每筆 [YYYY-MM-DD HH:MM] 發言者(userId): 內容 ＋ H 回覆: ...（契約見 ~/LineGroups/README.md，新群進駐時更新該檔現況區）。
- 既有公共社群（已獲准）：只聊天、不接長時間任務（長活引導回 DM）；只有被 @ 到的訊息才可回覆，未 @ 的一律不回。
- 未 @ 的訊息若 LINE 側不推 webhook 就不會送來、記不到——如實向 Ed 說明可記範圍，別假裝全記。

## 群組清單與在籍查證（bot 在哪些群、還在不在了）
- LINE 沒有「列出 bot 已加入群」的 API。列舉：在 `~/.hermes/logs/gateway.log*`、state、data 裡 grep `[CU][0-9a-f]{32}`（C=群、U=使用者）取得曾互動的 chat ID，再逐一对官方 API 驗證現籍。
- 在籍驗證：Messaging API 的 Get group summary 端點（api.line.me 的 group/{groupId}/summary），Bearer 用 adapter 同源的 channel access token（讀檔帶入請求頭，值不外印）。200＋groupName＝還在籍；404＝已不在。
- 404 分不出「被移出」還是「群解散」——LINE 對這兩種都不推事件。對使用者只聲稱「現在不在了」，並以該群最後 inbound 訊息時間支撐（gateway.log grep `chat=<id>` 取時間範圍；`lifecycle event join` 給加入日）。
- 用 subprocess 抓 rotation log 時，glob 別直接當 grep 參數（不會展開、靜默回空）；整條包進 `bash -c` 讓 shell 展開。

## 未@訊息「照回」真相（12-25 定案，LINE 群僅@才回規則）
- 症狀：群內未@的訊息結束後，出現英文⚠️訊息「The model returned only a silence marker…（101字）」——不是 bot 故意回嘴。
- 根因鏈：LINE adapter 不帶 mention 資訊（MessageEvent.reply_expected=None）→ gateway 對人類 turn 禁止 intentional silence（run_turn_persistence `_shape_agent_response`）→ 把 [SILENT] 改寫成 `gateway.errors.unexpected_silence` 送出。
- 正規修法（優先生效，12-25 已上線）：`hermes config set platforms.line.channel_overrides.<chat_id>.allow_silence true --force`＝room 級允許靜默（response_filters.silence_allowed 健康結果豁免，run_config_loaders._room_allow_silence 讀 config.yaml）；跑中的 gateway 會自動套用並 hot-restart 該平台（「Running gateway applied it now: restarted line」），免手動重啟。代價：該頻道連「該回卻失敗」的 turn 也不吐⚠️（failed/partial/interrupted 仍由 health gate 擋下）。注意：allow_silence 要用 hermes config set 寫（真 boolean；字串 "true" 会被解析成 None），config.yaml 挡 agent 直接編輯。
- 輔助補丁（加碼，@判別更精準）：`~/TaskUpdate1210/line_group_mention_gate_<sha>.patch`（plugins/platforms/line/adapter.py）：開機向 /v2/bot/info 取 displayName（本帳號="Hernes (SAC)"），群組/room 訊息文字不含 "@<displayName>" 就標 reply_expected=False（silence_allowed 的 reply_expected is False 豁免）。程序碼補丁要 gateway 重啟才進程內生效（慣例：只從 Ed 終端機 `systemctl --user restart hermes-gateway`）；升級後補丁消失→必重打＋重跑 ast 抽 _group_message_addressed 單元測＋py_compile。
- 手打「@名稱」與真@無法區分（LINE webhook text 不帶 mention metadata），已註記 code docstring。
- 驗證法：下一則未@訊息後查 gateway.log——應見 "Suppressing intentional silence marker" 或 "silence marker kept silent"，且該 session 無 "[Line] Sending response"。

## 群內零工具零跑工（Ed 12-25 定案，公共社群適用）
- 已獲准公共群＝只聊天：回答一律憑認知直接給，**不得觸發 terminal∕掃網頁∕檔案∕長程查詢**；被問自身架構（本地∕雲端 LLM 等）憑已知答，不現場自查。
- 任何交辦（不限 Ed）→ 群裡只回一句「這個我 DM 處理」，實際執行改在 DM∕Home session；Ed 本人在群 @ 交辦也一样導 DM。
- 背景 job 的 watch pattern∕notify 投遞**禁止指向群 chat_id**；系統通知一律 Home DM。日誌出現「Watch pattern notification … line chat=C…」＝投遞誤標，要改源頭。
- 判據：進度氣泡（「⏳ Working… iteration… terminal」「Redirected current run」）出現在群＝跑工鐵證，直接違規定案。
- 12-25 違規案例：群內問「local 還是雲端 LLM」→ 群 session 跑了 13.6 分鐘 42 次呼叫的 terminal 自查，38 人目撃。教訓：「長活回 DM」不夠，必須零工具。

## 投遞除錯（沒回音排查路徑）
- journalctl --user -u hermes-line-tunnel ＋ -u hermes-gateway：LINE push 429 monthly limit ＝ Official Account 推送額度用盡。回覆走 replyToken 不吃額度 → 症狀為有訊息才回、主動推送全部消失。
- WSL 每次重啟，tunnel 重掛 webhook 約需 90 秒，該窗口訊息會漏。
- 額度耗盡期間：跳過類通知不發；未送達的排程報告留存於 cron output，使用者下次開口時第一時間補播。

## 坑
- LINE 不支援附件：檔案改送 TG（hermes send -t telegram:...）＋ LINE 留文字通知與路徑。
- 群組內容僅在該群自己的 session 可見；DM 裡無法代看群內訊息，別憑猜回覆群裡發生什麼。
