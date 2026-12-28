cmd 鍵值正典（v10 手機端讀取；鍵全在 cmd/cmd.txt，每行一鍵）
- mode=run|pause|probe|htmlprobe   run＝掃描輪開；pause＝排程不動 591（手動跑視為明示意志）；
  probe＝城市探測（pause 不擋；探測結果 out/probe-*.json 隨上行回傳）；
  htmlprobe＝抓一次網頁原檔（v13，pause 不擋；out/htmlprobe-*.txt.gz＋.json 隨上行）
- ridstart=NN ridend=NN  城市探測 rid 範圍（v13；預設 1..12）
- htmlurl=https://…      htmlprobe 目標網址（v13）
- target=<頁數>          顯式指定永遠優先於環境預設
- city=<城市碼>          蒐集範圍城市碼（tp=台北預設；新城市先探測再由 H 回填）
- regionid=<n>           城市↔regionid 回填（probe 結果由 H 判讀後下達；未回填城市＝不動手）
- cityname=<中文名>      城市顯示名（入列 city 欄）
- sections=<id:名,id:名> 區 id↔區名表回填（sectionprobe 探測產物）
- firstd=<id,id>         優先區掃描順序（先掃這些區再到全市）
- sectionprobe=1         區探測模式（需先有 regionid；1..39 各 1 頁）
- reset=1                清該城 citydone 旗標（重掃用）
安全線不受 cmd 影響：日額 250、每分 3 頁、熔斷階梯只在腳本內（推導=SPEC）。
注意：v9 讀不懂 probe/city → 會當成 run 續掃台北市。換城市指令一律等 v10 裝好才下。
