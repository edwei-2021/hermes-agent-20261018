---
name: hermes-local-voice
description: "Use when 本機語音工作：轉錄 Telegram 語音、合成語音回覆、掛接/修復 Hermes STT/TTS。"
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [voice, stt, tts, whisper, hermes]
    related_skills: [hermes-agent]
---

# Hermes 本機語音管線（STT／TTS）

## When to Use
- 收到「voice message could not be transcribed」佔位訊息、或需手動轉錄任何音檔。
- Ed 丟語音訊息（預設回語音）或要求合成語音。
- 部署、重建、除錯本機 STT/TTS 或 Hermes STT/TTS provider 設定。

正典設定（2026-11-08 部署）：
- **STT**：Breeze ASR 25（Whisper-large-v2 台灣語境特化）→ CTranslate2 int8，**CPU** 推論（不佔 Strata 的 3090 VRAM）。常駐 daemon 後 47s 語音→約 33s（RTF 0.71）。
- 掛點：config.yaml `stt.provider: breeze-asr` ＋ `stt.providers.breeze-asr`（type: command）。
- **TTS**：Edge TTS `zh-TW-HsiaoChenNeural`；hermes venv 的 edge-tts 必須 ≥7.3.1。
- 模型正典＝`~/models/breeze-asr-25-ct2`（ext4；原 /mnt/d 副本保留當備份——WSL 讀 /mnt/d 載入 13.9s vs ext4 3.4s）。
- **常駐 daemon**：`asr_daemon.py`（unix socket `~/.hermes/run/breeze-asr.sock`，一行 JSON 進出、內部鎖序列化）＋ systemd user unit `hermes-asr-daemon.service`（enabled）。`asr_breeze.sh` 優先打 socket、daemon 不在自動冷啟 fallback。消除每次轉錄 ~16s 的 import＋模型冷載入。
- 解碼：beam_size 預設 1（env `BREEZE_ASR_BEAM`；beam5 只快 13% 不值得）。
- 模型：`/mnt/d/h-data/asr-models/`（hf 原權重 + `-ct2` int8）。引擎 venv：`~/.hermes/envs/asr`。
- config 變更或 edge-tts 升級需重啟 gateway（重啟只能由 Ed 的終端機執行）。

## 手動轉錄（gateway 未重啟／自動 STT 失敗時）
```
bash ~/.hermes/scripts/asr_breeze.sh <音檔> [輸出檔]   # 無輸出檔→stdout
```
- Telegram 語音落在 `~/.hermes/cache/audio/*.ogg`。
- env 覆寫：`BREEZE_ASR_LANG`（預設 zh；空字串＝自動偵測）、`BREEZE_ASR_MODEL`、`BREEZE_ASR_PROMPT`。

## 合成語音回覆
用 hermes venv 的 edge-tts 寫 **.py 檔**再執行（行內長字串 heredoc 易出 syntax 錯），語音檔存 `~/.hermes/cache/audio/`，回覆訊息中獨立一行 `[[audio_as_voice]]`、下一行 `MEDIA:<絕對路徑>` → Telegram 原生語音氣泡。Ed 丟語音時預設用語音回（可附文字重點）。

**正典做法（Ed 2026-11-14 確認）**：一律用 edge-tts CLI 顯式指定台灣中文語音，禁直接呼叫 `text_to_speech` 工具做中文內容：
```
~/.hermes/installs/*/environments/*/venv/bin/edge-tts --voice zh-TW-HsiaoChenNeural --rate=-8% --file <文字檔> --write-media <輸出>.ogg
```
- ⚠`text_to_speech` 工具在 config 未設 tts voice 時用 edge 預設**英文語音**（en-US-AriaNeural）→中文字元整個跳過，聽起來只剩英文和數字（11-14 實測踩坑）。正典鍵＝`hermes config set tts.edge.voice zh-TW-HsiaoChenNeural`（已於 11-14 寫入 config.yaml），生效驗證（11-14 實測）：`text_to_speech` 工具每次呼叫即时重读 config——改完下一条语音即正常（Ed 确认台湾女声），**不需重啟 gateway**。
- 內容要口語化：短句、慢速（--rate=-8%）、數字寫成「約六成／兩千三百七十萬」這種唼法，禁小數點與符號（「零點五五」寫成文字），長報告易斷句不清。
- **語助詞淡短規則（Ed 11-19）**：句尾語助詞（哈/喔/啦/對吧）一律淡、短、輕，不拉長音不加重——文字稿盡量不寫語助詞、句尾收在實詞上；用 `text_to_speech` 時另在 instructions 加「所有句尾語助詞淡、短、輕」（edge 有效；11-19 實測：只拿文字裡的哈不夠，要同時加 instructions 才過關）。

## Command provider 語義（Hermes）
- 輸出解析：非空 `{output_path}` 檔 ＞ stdout；`normalize: true` 會先把 webm/opus 轉 16k mono m4a 再餵命令；`timeout` 為鍵名。
- 自訂 provider 名稱禁與內建撞名（local/local_command/groq/openai/mistral/xai 永遠優先）。

## 坑（每個都實測過）
- **command provider 入口腳本必須 `chmod +x`**：gateway 用 `/bin/sh -c "script args"` 直接執行 → 無+x 時 exit 126 "Permission denied"，語音默默退回未轉錄佔位訊息（日誌 gateway.log "Voice transcription failed ... code 126"）。用 `bash script` 手動測會掩蓋此問題——要照 `/bin/sh -c` 方式測。
- **av 必須釘 `av==15.1.0`**：新版 av 移除 faster-whisper 傳給 `av.open()` 的 `metadata_errors` 引數 → 解碼直接 TypeError。降 faster-whisper 沒用，降 av 才是對的旋鈕。
- 本機新 venv 沒有可用的 pip（python3.12 無 ensurepip；uv 造的 hermes venv 也沒有 pip）→ `python3.12 -m venv --without-pip <dir>` ＋ get-pip.py 引导。
- edge-tts ≤7.2.7 連微軟 WSS 回 **403**（Sec-MS-GEC token 輪替）→ 在 hermes venv 內 `python -m pip install -U edge-tts` 修復。
- patch/write_file 工具**拒改** `~/.hermes/config.yaml`（安全守門）→ 用 `hermes config set`；動態鍵（`stt.providers.<自訂名>.*`）會被 CLI 驗證器認不出，加 `--force` 即可寫入——優先走這條，別急著重寫 YAML。
- `yaml.dump` 重寫 config.yaml 會**無聲丟光所有註解** → 動工前先 `cp config.yaml config.yaml.bak-<date>`。
- Whisper 系 ASR 對專有名詞會給語音正確、字錯誤的結果（例「沈伯洋」轉成「沈柏楊」）→ 轉錄文中的人名地名在複述前先搜尋核對。

## 進線媒體下載 TimedOut（照片／附件收不到）
- 症狀：Telegram 佔位訊息「attempted to send a photo/attachment but it could not be downloaded (TimedOut)」，重傳仍失敗。先 `find ~/.hermes/cache/images ~/.hermes/cache/audio -newermt "-30 minutes"` 確認檔有無進線——檔沒到就明說收不到，禁憑空描述內容。
- 診斷階梯（逐層，別跳步）：
  1. `curl https://api.telegram.org/bot<token>/getMe`（token 從 `~/.hermes/.env` source，勿印出）→ 通＝API 連線沒問題。
  2. 受控往返測速（寫成 .py 檔執行）：sendDocument 50KB 測試檔→`getFile`→curl 拉 CDN，`-w "%{http_code} t=%{time_total}s %{speed_upload}/%{speed_download}"` 記每步退出碼與速度，定位卡上傳還是卡下載。測試訊息事後 `deleteMessage` 清掉。
  3. 上傳卡住→`curl --resolve api.telegram.org:443:<ip>` 逐 IP 探（149.154.166.110 / .167.220 / .175.53 / 5.14.9.220）：全掛 ~3KB/s＝Telegram 專用路徑被線路限流，非單一壞 IP、非設定問題。
  4. 對照組：`curl -X POST --data-binary @1MB https://speed.cloudflare.com/__up` 正常（MB/s 級）＝只有限 Telegram 路徑，屬**間歇性視窗**，無本機解法→復通窗口（重跑步驟 2 通過時）請用戶重傳。
- 根因有兩種會疊加，都要查：(a) gateway `HERMES_TELEGRAM_HTTP_READ_TIMEOUT` 預設僅 20s（plugins/platforms/telegram/adapter.py 的 env 預設）會打死幾 MB 大圖→systemd drop-in `~/.config/systemd/user/hermes-gateway.service.d/` 放 `Environment="HERMES_TELEGRAM_HTTP_READ_TIMEOUT=300"`（connect 20）＋`daemon-reload`；生效需 gateway 重啟（只能 Ed 執行）。(b) 上述限流視窗——**放寬逾時後仍 TimedOut 就往 (b) 查**，勿重複改逾時。
- 驗證 drop-in 已生效再下結論：`systemctl --user show hermes-gateway -p ActiveEnterTimestamp`（重啟時間）＋ `tr '\0' '\n' < /proc/$(systemctl --user show hermes-gateway -p MainPID --value)/environ | grep READ_TIMEOUT`（env 有無進程）。改完未重啟就再次失敗≠修復無效，先告知用戶要他重啟。
- 坑：`curl -F document=@~/...` 的 `~` 在 `@` 後**不展開**→上傳靜默沒發出、回應空字串；一律絕對路徑。複合命令裡放 /dev/tcp 端口掃描會觸發安全閘門被擋（掃之前先問用戶有無本地代理工具，多半直接問得到答案）。
- 重啟前用戶急著傳檔：請他壓縮解析度或改以「檔案」模式發送繞道。

## 深度參考
- 完整重建流程（下載/轉 CT2/config）：references/setup.md
- 第二張 GPU 分流評估（1070/V100/Arc）：references/gpu-for-voice.md
