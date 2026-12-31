cmd 鍵值正典（v10 手機端讀取；鍵全在 cmd/cmd.txt，每行一鍵）
- mode=run|pause|probe|htmlprobe   run＝掃描輪開；pause＝排程不動 591（手動跑視為明示意志）；
  probe＝城市探測（pause 不擋；探測結果 out/probe-*.json 隨上行回傳）；
  htmlprobe＝抓一次網頁原檔（v13，pause 不擋；out/htmlprobe-*.txt.gz＋.json 隨上行）
- mode=detail（v29）    詳情頁衝刺：URL 清單走 repo urls/urls.txt（H 推送）；
  產物 out/detail-*.jsonl.gz（含 raw gz_b64 雙存）隨上行；斷點 state/detail_done.jsonl 續抓
- deadline=HHMM（v29）  本機時鐘到點優美收尾（Ed 12-31：手機只做到半夜 12 點）；僅 detail 用
- ridstart=NN ridend=NN  城市探測 rid 範圍（v13；預設 1..12）
- htmlurl=https://…      htmlprobe 目標網址（v13）
- cap=<頁數>             v27（Ed 12-30 定案）每輪頁數上限：逐輪下、每輪可不同；
                         無鍵→預設 200。舊 target= 鍵向後相容（cap 優先）
- target=<頁數>          顯式指定永遠優先於環境預設
- city=<城市碼>          蒐集範圍城市碼（tp=台北預設；新城市先探測再由 H 回填）
- regionid=<n>           城市↔regionid 回填（probe 結果由 H 判讀後下達；未回填城市＝不動手）
- cityname=<中文名>      城市顯示名（入列 city 欄）
- sections=<id:名,id:名> 區 id↔區名表回填（sectionprobe 探測產物）
- firstd=<id,id>         優先區掃描順序（先掃這些區再到全市）
- sectionprobe=1         區探測模式（需先有 regionid；1..39 各 1 頁）
- reset=1                清該城 citydone 旗標（重掃用）
v27 額度模型（Ed 12-30 定案）：**無每日限額**，改每輪上限 cap（預設 200），
額度由 Ed 逐輪經 repo 決定、每輪可不同。單 IP 250/日降為**透明參考線**
（開工警示建議飛航換 IP，不擋）。節奏每分 3 頁、熔斷階梯仍只在腳本內（推導=SPEC）。
注意：v9 讀不懂 probe/city → 會當成 run 續掃台北市。換城市指令一律等 v10 裝好才下。

## v23（12-29）指令通道改純 git
- 根因：GitHub 對 python 客戶端（urllib/http.client）contents API 一律 404（雙機四組合實測；同機同時 curl/git 200）；且 fetch 側 inline helper 引號 bug（could not read Username）。
- 修法：收指令改 `git fetch`＋`git show FETCH_HEAD:cmd/cmd.txt`；憑證統一 `store --file=~/.phone591/cred`（token 檔為唯一輸入，cred 是衍生檔、自動重生成），clone／fetch／push 三處共用。
- 安裝新增即時驗收：收件通道 OK（fetch 通）＋上行通道 OK（ls-remote 通），失敗当场講。
- zip sha 正典：v23:82a3791918b9。
