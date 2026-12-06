---
name: t5a-playbook
description: Use when 重跑或說明任務5A：台北市三區域低單價公寓報告（口徑、區域多邊形、執行鏈、下架覆核）。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [real-estate, task5a, taipei, report]
    related_skills: [t5b-pipeline-guard, tw-property-listing-scan, tw-property-valuation]
---

# 任務5A（台北市三區域低單價公寓報告）

## When to Use
Ed 要求重跑/修改/說明任務5A，或口語出現「三區域」「三個區域」「5A」——**Ed 說的「台北三區」＝5A 的三個座標多邊形，不是行政區**；先導向 5A 再確認，別按行政區去翻任務清單。

## 詞彙與範圍正典
- 圈選依據＝三個座標多邊形（非行政界線），定義在 `~/Task5/scripts/t5a/t5a_pick5.py` 的 `Z1/Z2/Z3`：Z1 中山—松山大框（25.0315–25.0667, 121.5147–121.5683）、Z2 中正小框（25.0256–25.0315, 121.5192–121.5375）、Z3 南方三角形。各輪 PDF 腳本沿用同一組。
- 歸屬判定用詳情頁 pin；pin 與登記地址定位差 >2km 反查覆核、假 pin 排除。
- 口徑正典（含各章門檻數字與歷輪結算）：`~/Task5/data/t5a/RESUME.md`——引用門檻前必读该档，本 skill 不複製數字以免漂移。

## 執行紀律（Ed 規則，每輪必守）
- 手動觸發任務，不排程；開工前**重掃驗池新鮮（雙向 diff）**，租盤 live 池與法拍池先查新鮮度閘（pool_registry）。
- 交付預設＝PDF＋互動地圖 html＋KML 三件，落 `~/HousePurchase/任務5A…`；PDF 用 reportlab toolchain python（`~/.hermes/tools/python-3.14.7`）。**格式以 Ed 當輪指定為準**（12-05 housedb 基礎輪改為 TXT＋KML，免 PDF/html）。
- 以 housedb 為基礎的輪（Ed 12-05 起）：掛牌池／座標／公設比／去重／快照回溯直接取 houses.db（細則見 housedb-pipeline skill）；實價橋接暫沿用舊鏈（Ed：實價庫後續另建）；租金池另行重掃（沿用 1120 r_rent_ids/r_rent_fetch 六區鏈）；舊池 diff 基準＝上一輪 `台北市_1120.jsonl` 聯集（r1_cand v3 過濾：非住宅/新建案/總價>3000萬剔除）。
- 公設比門檻（第二章 ≤20%）**只認頁面直接標示值**（Ed 12-05 裁決：「1+2 取聯集當直接值，3 只當參考註記」）；直接值正典聯集＝BFF 詳情 `info["3"]["RatioRate"]["value"]`（頁面直接標示，電梯產品覆蓋高、公寓自然缺值）∪ housedb `attrs.public_ratio`（掛牌頁直接標示 %）；詳情頁「(權狀−主建−附建)÷權狀」分解式一律算推定、只進附錄標註有推定值者——注意 1120 輪第二章用的正是此分解推算值，復用舊腳本/舊欄位時先確認其性質，別把推算值當直接值過線。
- 信義Ⓢ對照章重掃＝`bash ~/Task3/scripts/sinyi/run_city.sh 台北市`（sale＋rent 一次刷新並寫 pool_registry，勿自行改掃法）；信義池非當日檔不代表要全量重掃前先查 registry 時間戳。
- 新掛 7 日內下架者不列；大同區興城街地上權警示固定放警示章。

## 執行鏈（v6.1 版式，歷輪目錄 `~/Task5/scripts/t5a{date}/`）
1. s1 diff＋VICE 詞彙映射（新舊池對比、續存/新掛/下架分類）
2. s2 公設比增量 → s2b 座標（正源＝591 BFF `location.lat/lng`，ware.positionRound 不存在）
3. s3 實價橋接：2km、同建物形態、3 年、限 20 件；沿用舊 `cases.json` 快取只補抓缺件，但 med/ratio 一律以本輪現價重算
4. s4 PDF＋map 腳本（KML/互動 html）
- 章節結構：第一章無電梯公寓（1–3樓）、第二章低公設比電梯、特別放行、信義Ⓢ對照章、查證清單章（土地持分/格局未登者）、與任務二法拍交互比對章（法拍套三區域：土地持分 <100% 或總價超線者不入主清單；反向由 591 掛牌端查拍賣程序，雙向互補）。

## 下架件覆核（雙線，報告附錄要寫結論）
- 複核名冊＝上一輪**入選名冊**（12-05 正名＝`redo1120_final.json` 的 A/B/B_cut/SY 組，非 `final5.json` 預篩備選池——拿備選池會混入大量未入選件）；信義組（SY）用 code 對新信義 jsonl 比對，591 組用 houseid 對本輪池比對，兩套 key 別混。
- **池消失 ≠ 下架，必逐件詳情覆核**：BFF 詳情 `ware` 欄位是 `status`（不是 `state`，ware.state 取不到全變 None）——ware 空＝已刪除、status=2＝**仍在售**（12-05 實測：1120 入選消失 235 件中 129 件=55% 仍在售，純屬 591 列表漏抓！）、status=3＝下架；仍在售者補抓詳情（含 RatioRate）重套門檻併回章節，報告附錄寫結論。
- 補抓仍在售件最省事：把 id 併入 `needfetch_*.json` 重跑 r3_fetch／det_ratio 鏈（resume 讀既有 det_*.jsonl 自動只抓增量）。
- A線「另掛」：591 全站 keyword 檢索已死（list route 404、BFF keyword 被無視、m.591 空）→ 只能 `web_search site:sale.591.com.tw 路段＋巷`，命中必過 `m.591` HTTP 200 存活驗證；confirmed＝同路段＋(同巷 或 死者資料無巷)。
- B線「成交」：實登當季檔按路段/巷弄＋權狀面積 ±25%；實登地址欄已是完整路徑**勿再前綴行政區**、全形數字先轉半形；巷弄級命中證據最強。
- C線「換牌重掛」（下架件有無同物件新掛牌）：列表池無街無座標、無法用 pin 比對——正解兩段式：①粗篩＝同 section_name＋權狀坪 ±2%＋總價 ±6%（名冊欄位用 sec 欄拼路段，報告存檔的 addr 常無行政區前綴、別拿正則強拆）；②只對粗篩命中件抓詳情 `info["2"]["zAddress"]` 比路段前綴，路段相同才算換牌、僅同區同價大概率是不同物件，回報分「同路段（強）」與「僅相似（弱）」兩級。
- 詳情頁 address 欄 SSR 常為空、BFF 常節流 → 用搜尋 snippet 做巷弄核對。
- 兩線皆無 → 附錄註明「無另掛無成交線索」，不得沉默省略。

## 池掃描範圍（BFF 列表輪）
- 池掃描＝591 BFF 列表 API `regionid=1` 全台北市（~2.5 萬件 ≈30 分鐘 JSON）：Z1 正典框涵蓋**大同與大安**，只按中山/松山/中正逐區掃會漏件；最低限度要蓋中正1、大同2、中山3、松山4、大安5、信義7。
- list JSON 實際可用欄位＝unitprice/ratio/area/section_name/posttime/houseid（**street_name 與 position 座標幾乎全空**，12-05 實測 18402 件僅 14 件有街名、座標全 None——路段與座標一律只能從詳情 API 取）→ 列表層預篩每坪≤115萬（`upPrice` 參數被伺服器無視，要本地過濾），只對過線件抓詳情頁補座標/規格。預篩必剔 `is_pro_advertisement`／`embed_ad`／`is_newhouse`；`unitprice` 型別 int/str 混用，比較與排序前先 `float()` 轉換。
- 詳情抓取沿用 `r3_fetch` 鏈（BFF detail API、`det_*.jsonl` 可續跑）：主迴路 sleep 虽小但實際延遲 ~4s/件，單分片太慢，用 3 分片並行（1120 precedent 節奏）；列表層 unitprice>0 者才需抓，>門檻價帶者不必浪費詳情請求。

## 法拍章看門狗（第四章標的）
- 腳本＝`~/.hermes/scripts/watch_auc5a.py`（每日 12:30/19:30、僅狀態變更發 TG 群）。排程不在 default crontab/cronjob list——在 **watchdog profile**（`~/.hermes/profiles/watchdog/cron/`），查預設清單找不到時去那裡找。
- 標的拍定/承受 → 先問 Ed；Ed 准停追後**兩處都改**：TARGETS 條目移除（留註記）＋ `~/Task5/data/watch_auc5a/state.json` 刪對應 key，只刪其一基線會殘留。
- `serp` 模式比對搜尋引擎 snippet，來源文案換字就會誤報變更——比對欄位縮到拍次/底價/開標結果等實質值；收到 diff 通知先查實質（拍定結果用 web_search 新聞源），再回報。

## 坑
- **591 詳情頁連結正典格式＝`https://sale.591.com.tw/home/house/detail/2/{houseid}.html`**（type 段用 2 通用于公寓/華廈/電梯大樓，type=1 會 404，實測 200 驗證）；`sale.591.com.tw/list/{id}` **打不開**（Ed 12-05 退件糾正）——報告/KML/TXT 任何給人點的 591 連結一律用 detail 格式，只有 API 端點（bff-house）才用 id 直取。
- 列表/詳情 `room` 是「3房2廳2衛」文字，`float()` 直接炸或靜默變 0 讓章節變 0 件——正規 `re.search(r'(\d+)房', ...)` 解析後再比 ≥2。
- 實價單價換算：LVR `單價元平方公尺` 是**元/平方公尺**，轉萬/坪要 **×3.305785÷10000**（誤寫 ÷3.3 會低估約 10 倍、中位變 6.8 萬這種荒謬值）；更穩做法＝總價(萬)÷權狀坪，與 591 權狀坪同單位。
- 來源標籤重構後章節判斷的 src 白名單要同步改（12-05 把 'list' 換 'page' 時漏改 filter→直接值 1036 件卻報第二章 0 件）；覆蓋數與門檻數對不上時先查 src 名單，別急著懷疑資料。
- Ed 問「哪一個是台北三區」類問題：答案是任務5A（交付檔名就含「三區域」）；其餘任務的區Coverage（housedb＝中正/中山/松山種子＋1500–3500萬價格帶、1127A＝9 區池）不是他要的，給 5A 用前必須依本輪族群閘重掃。
- 框座標唯一正典＝`t5a_pick5.py` 的 Z1/Z2/Z3 原文，復用歷輪腳本前必替換：舊腳本內含的框可能非同版（1120 `r_sinyi.py` 三框座標不同且 Z1 含大同區名稱），照抄會錯 chapters 範圍。
- 法拍端來源：新建掛/拍次狀態更新（Ed 手動貼的案件）先核對是否落在三區域與章節門檻內，再問 Ed 入候補還是獨立追蹤，不自行入列。
- 報告被退件（缺件/錯誤）時＝整份重做，走全鏈，勿打補丁式修補單頁。