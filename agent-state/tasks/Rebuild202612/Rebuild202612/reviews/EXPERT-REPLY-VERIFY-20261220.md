# 12-20 專家回覆包驗證紀錄（H，2026-12-20）

來源：Ed 投遞 `hermes-review-20261220 (1).zip` ＋ `REVIEW (2).md`（zip 內 REVIEW.md sha 前綴 d56ecea9 與 Telegram 檔一致）。
錨點：L4 pin `2f940dda4ce1a6ae53352d3530c5004090e06218`、L0 pin `fcc29a2f12457e883cd6d94ce920565f7e773cff`。

## 前置確認
- 兩 repo 工作樹乾淨；open PR＝0（兩 repo）。
- pin(2f940dd) vs L4 main(eb0e65b) 代碼 diff＝0，僅差 docs/EXPERT-REVIEW-20261220.md（+89 行）→ patch 於 pin 驗證後可直接套用 main，無需 rebase。
- 兩 patch 各自只動本 repo 檔案（L4: adapters/managed_browser/live_matrix＋2 測檔；L0: cdp/ledger＋1 測檔），無跨 repo 混入。
- `git apply --check` 兩邊皆過，於 detached worktree（scratch/review1220/l4、/l0）套用小節。

## 逐字再現結果（離線，repo .venv）
| 宣稱 | 實測 | 判定 |
| --- | --- | --- |
| L4 基線 115 passed | 115 passed @pin | ✓ |
| Q2 探測 red | 11+1 支全 failed @pin（比宣稱「前6紅」更多紅） | ✓  defects 屬實 |
| 套 patch 後 127 passed | 127 passed | ✓ |
| L0 close-race probe red @frozen | failed（close 先於 pending RPC 返回） | ✓ |
| L0 套 patch 後 green | close-race passed；全 suite **284 passed, 3 subtests**（含 E1–E10 匯流排 suite，基線 283）無迴歸 | ✓ |

## 裁決建議
- 採納：B1–B5（Q2 源形狀契約、Q3 關閉競態 quiesce、M08 空閘改驗證式空結果）。
- Q1 信義售、Q4 土地：維持 degraded/probe，不合源（照專家裁決，需 bounded trace/fixture 再議）。
- Q5 分級 Promotion 閘 0→3：照走，Stage 1 起須另開 scratch pool、限速以 L0 為準。
- 已知限制（專家自陳，如實轉記）：SIGKILL 無法執行 Python 收尾；daemon 回覆遺失仍需 lease 對帳；信義空 sitemap 採保守 degraded（可能讓真空源維持 partial，防誤撤）。

## 待辦（卡 Ed 決定）
- 兩 patch 目前只在 scratch worktree，未入正式 repo。依「未合併 PR ≤2」規則一次一支：建議先 L4（誤撤資料安全閘）→ 合併後再 L0。
- 核准後動作：branch＋測檔加 provenance 頭收編進 tests/integration/、SPEC §-table 記裁決、push、CI 輪詢到終態、blob 連結交付。
