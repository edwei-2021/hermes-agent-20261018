Ed 鐵律：更新任何檔案前，先從盤上「Ed 修改好的最新版本」開始（git pull＋重讀檔案＋sha 核對），絕不用記憶舊版覆蓋他的修改。
§
profile config.yaml 不能用 patch 改（安全擋）；用 `HERMES_HOME=~/.hermes/profiles/<p> hermes config set KEY VAL`，首次呼叫可能 >60s，給足 timeout。
§
auxiliary.vision.timeout 已設 1200（Ed：Strata vision 是 XHigh 模式，300s 會 timeout）。