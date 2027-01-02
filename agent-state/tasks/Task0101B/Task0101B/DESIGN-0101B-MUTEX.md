# DESIGN-0101B：手機／本機 抓取互斥（mutex）機制設計文件
版本 v1（2027-01-02）｜狀態：**待 Ed 審閱，審過才動工**

## 一、因果鏈（為什麼要做）
1. 本機（FloatIP1）與手機（Termux 591 中繼）是兩個獨立出口，各自有 350 頁/日/IP 額度。
2. 兩端目前**無協調**：同一掛牌（pk）可能被兩端各抓一次＝額度雙燒＋行為雙暴露（同一 pk 兩個 IP 短時重複拜訪＝站方最好的標記指紋）。
3. 手機端我不能直接-drive（黑 box、隨時可能斷電／斷網／被殺 app）→ 協議必須：最小、單向可驗證、**崩潰路徑有自動收尾**（手機死了不能留殭屍鎖等人清）。
4. 兩端唯一可信共用媒介＝GitHub repo（雙方都能 git push/pull；push 本身是原子操作，天然可做 CAS）。

## 二、機制（六步，Git 佇列＋CAS 認領＋租約）
**Repo**：`edwei-2021/scan-queue`（新建 private；結構極簡）
- `queue/<任務>.txt`：待抓 pk 清單（本機生成、手機唯讀）
- `claims/<任務>/<pk>.json`：認領凭證 `{who, ts, lease_s}`
- `done/<任務>.txt`：完成 pk 追加帳

1. **讀快照**：認領前 `git fetch` → 以**當下 commit SHA 固定**一次讀 queue＋claims 全快照（禁本地快取——快取＝race 窗口）。
2. **認領＝原子 commit**：選一個「在佇列、無未逾期 claim」的 pk → 寫 `claims/<pk>.json` → `git push`。push 被拒＝有人先一步 → 回到步驟 1 重讀重試。这就是 CAS，**不需要任何鎖服務**。
3. **租約（lease）**：claim 內 `lease_s=1800`。推導：詳情頁抓取中位 ~10s × 端側批量 60 頁 × 冗餘 3 ≈ 30 分鐘。**逾期的 claim 任何端可直接刪除並接手**＝手機當機/斷電的自動收尾（解決「手機無 release 且無人清」）。
4. **完工**：抓到資料回檔（JSONL append）＋刪除 claim ＋ pk 追加 `done/`（一次 commit）。
5. **續租**：長批量每半個 lease 更新一次 claim.ts（續租＝commit）；未續租視同死。
6. **對帳**：本機看門狗每日比對 queue − done − 有效 claims ＝ 遺失件；遺失>0 報 Home（不自動重排，由我判定）。

## 三、鐵律（三條）
1. **未認領禁抓**：端上任何工具呼叫前，必須已持有該 pk 的有效 claim（本地可驗證：claim 檔＋未逾期＋who＝自己）。
2. **衝突先重讀禁覆蓋**：push 被拒一律 fetch→重讀→重試；禁 `push --force`、禁改他人 claim。
3. **單 pk 單出口單日**：同一 pk 同日只允許一個出口抓一次（done 檔為終態；重抓須手動從 done 移出，留痕）。

## 四、狀態機（含崩潰路徑）
```
 queued ──認領(push ok)──> claimed(lease 30min)
 claimed ──抓完(commit done)──> done            [終態]
 claimed ──續租──> claimed(重置 lease)
 claimed ──lease 逾期──> queued（任何端可刪 stale claim）
 claimed ──端抓失敗(404/下架)──> done(not_found=1) [終態，留痕]
 push 一直被拒(網路) ──> 端停手等 5 分鐘重試；連續 30 分鐘 ──> 該端今日停抓（禁繞過）
```
崩潰收尾全覆盖：端死＝lease 過期自動回收；repo 不可達＝停抓（寧停不重抓）。

## 五、成本與不影響 0101A 的證明
- 認領一次＝1 commit；抓 1 頁 ≈ 認領 1 次的 git 流量，GitHub 不計 591 額度。
- 外連量零增加：認領只碰 GitHub，591/信義請求數不變。
- 手機端改動最小：只需 git + 讀写 3 個檔案，無需常駐服務。

## 六、未决點（要 Ed 拍的）
1. repo 名稱／要不要掛在 hermes-housedb 下當子目錄（建議獨立 repo，housedb 是資料層、這是協調層）。
2. lease 30 分鐘是否合你對手機端節奏的認知（手機批量若 >30 頁/輪需同步放大）。
3. 手機端誰改：我出 Termux 端腳本＋你部署，或手機端维持你手動流程只加認領指令。
