# 任務3A 正典管線（11-04 v4 口徑）

workspace：`~/.hermes/cache/scratch/tsmc5/`；鏈：`house_scan_1104.py`(BFF 全量掃) → `select3a.py`（篩選池+定位+分母+選池）→ `match3a.py`（實價/出租對照）→ `fetch_area.py`（權狀坪覆寫 area3a.json）→ `report3a_v3.py`（純文字渲染，BS/BC 分組）。

## 口徑（Ed 11-04 定案）
- 比率分母＝**附近2km內同建物形態、3年內實價登錄中位**，引擎直接 reuse `~/.hermes/cache/scratch/b3/geonear.py::near_med`＋`~/.hermes/cache/geo_pool/{tn,ks}_bld.pkl`（已門牌級定位）。行政區中位已停用。
- **坪數窗正典＝權狀坪（area3a.json，area[u]=[坪,主坪] 直接是坪數）**：near_med 的 ±0.55~1.8×坪窗若誤用列表頁使用坪（約權狀0.3~0.6×）會撈錯對照組（小坪數高單價件）。正解＝報告端在 area 覆寫後就地重算 med/ratio（denom3：載 geo_pool＋格網＋near_med，在排序前執行），select3a 端的使用坪分母僅供選池暫排名；match3a 對照候選窗同樣先查 AREA_M 再退回 t['ping']。
- 階梯放寬（不足3件依序）：電梯大樓↔華廈同族2km → 同型3km → 3km內不限型式（僅供參考），標 `lv` 欄；仍不足→ ratio=None，報表顯「比率 —」。
- select3a 用 0.02° 格網預篩再呼 near_med（全池線掃 2000×7萬會爆），格徑 ±2 格（≈4.4km）覆蓋 3km 階梯。
- 台積電近距＝**3km 圓內全列**（非前10名）：select3a 以廠區中心锚點 km≤3.5 取超集，同社區留比率最低一件；報告端 fab_bounds centroid haversine ≤3km 終濾（锚點 hypot 與 haversine 微差故預篩留邊際）。
- 圓內補抓：列表地址質心距任一圓心≤3.8km 的物件也抓詳情，避免「不在行政區清單又不在 pre_ratio 前95」的圓內漏網。**定位鍵＝`section_name`＋`address` 併成 `市+區+地址` 全串送 DoorDB().geo()**——BFF 列表的 `street_name` 可能整池全空（實測高雄市 0/19392），靠它預篩會靜默補抓 0 件；`address` 不帶區名前綴一定 miss，務必拼區。地址無門牌號，geo 只到道路/巷弄質心（±1km），故只能當預篩超集（留 3.8 邊際），終濾仍靠報告端詳情頁門牌座標。

## 地標近距類別（台積電近距、夢時代近距…同一套模式）
- 任意地標圓心定位：`from doorlib import DoorDB; DoorDB().geo('完整地址含市區路號')` → (lat, lng, '門牌')。別手扒 door.db SQL（表結構 code/road/xiang/nong/hao/e/n，無 addr 欄、code 非縣市字首）。
- 新增圓心類別步驟（照抄台積電近距接線）：
  1. select3a：圓心常數 → circle_extra 的 `centers` 清單加入新圓心（路段質心≤3.8 也補抓詳情）→ fine 迴圈加 `km_<名>`（僅適用市，否則 None）→ 選群＝門牌座標≤3.5 超集＋同社區留比率最低一件＋依距離排序 → 寫入 out 群組鍵。
  2. match3a、fetch_area、report 的 `('profit30','tsmc10',...)` group 實组都要加新群名（report 另有 area/denom 覆寫迴圈、tmap、**rawmap 三處**——rawmap 漏加新群 raw 行，block() 取 `sale_cands` 直接 KeyError）。
  3. report：終濾必用 latlng→圓心 haversine ≤3.0 复查（hypot 超集邊界會漏進 3.0~3.5 件）；`_ek=(標籤, km)` 即可重用 overview/block 的距離欄；群組空則不出檔。
  4. **交付前覆核預篩**：補抓與選群都 print 件數並獨立復算——拿掃描池直接以同一條件數一遍（eligible 行經地址 geo 後圈內應有 N 件），選出數與 N 差一個量級（如繁華商圈 3km 圈只出個位數）＝預篩失效，先審再交。圓內補抓印出 0 也是紅旗，不是「圈內沒有」。
- `_ek` 是跨檔共用欄：多圓心渲染按順序後設覆蓋（先 fab 檔寫完再蓋地標值）；with_km=False 的檔（獲利空間）不印距離，覆蓋無害。

## 詳情頁欄位級過濾（例：土地所有權判定）——瀏覽器逐件查核法
- 591 新版詳情頁**已無「其他資訊／土地權屬」欄**，BFF `bff-house.591.com.tw/v1/web/sale/detail` JSON（SSR 頁與列表 API 也都無）——詳情頁級欄位在 HTML/API 都找不到時別再猜 API endpoint，直接真實瀏覽器渲染後從文字判定。
- 判定口徑（「要有土地所有權」類需求）：渲染後 innerText 抓 `土地坪數\s*：\s*([0-9.]+)坪`（備援 `土地(?:面積|持分|權屬)?\s*[:：].*?([0-9.]+)\s*坪`）＋描述文字——描述區塊標籤**不一定是「物件描述」，可能是「屋況特色」**，只找前者會 desc 全空、全部誤判未確認。土地坪>0 或描述明載 含土地／土地所有權／與建坪同時移轉 → 有；含 地上權／土地承租／租賃／繳地租／土地不含／僅建物／承租國有 → 無；皆非 → 未確認（不列入、交付時報查核數與各分類計數）。所有權含共有持分視為有（先與 Ed 確認口徑再出）。透天/店面常無土地坪欄，主要靠描述關鍵字。
- 掃描控制：依排名順序逐件查、湊滿 N 件即停（不必掃全量）；verdict dict 每案件 flush 到 workspace JSON（瀏覽器中途崩潰 `_stdout_get` 重跑即續；ERR 件先從 dict 刪除才重試）；每件 sleep ~2.4s。渲染等待不足＝土地坪誤空，寧可多等。

## 「單價升冪、帶內差<閾值改總價」類排序的實作與驗收
- 分帶必在**過濾後**名單重建：先過濾→按單價升冪→錨定帶（unit − band[0] ≥ 閾值才切帶）→帶內總價升冪。沿用過濾前全量名單的帶界，刪行後會洩漏錯帶。
- 驗收＝用同一演算法在來源資料重建「預期 id 序列」與成品逐筆比對；**禁在已重排的輸出上重跑貪心分帶驗證**——錨點落在置換後的行會產生大量假性帶違規與假性單價非單調（帶內總價排序本來就允許單價小回落）。

## 坑
- **分母池必健檢**：建格網/取分母前先過滌 `ping < 5`（車位、持分）與極端單價（<4 或 >150 萬/坪，登記誤植）——偏區同型樣本少時，幾筆小面積極值件就能把中位拉到數倍（實測鄉村透天分母 97 萬/坪、比率假折至 0.2x）；3B geonear 同池同要。
- **報告端重算後 ratio 又可能變 None**（權狀坪窗與使用坪窗樣集不同）：連 report3a 在 area 覆寫段之後的 `prof = sorted(...)` 也要 None-safe key，不只是 select3a。
- 驗數別用固定兩位數編號 grep（`[0-9]{2}`）：全列檔編號破百（BC100+）會漏數，用 `(BS|BC)[0-9]+｜` 並與檔頭宣告數交叉對核。
- POOLTYP 映射：591 公寓/別墅/洋房 → 池內 公寓/透天厝（詞彙不一致會靜默 0 命中，同 3C SIDE_MAP 教訓）。
- 新口徑重跑只重跑 select3a 之後（掃描池與 detail 快取可續用）；改坪後報告端 area3a 覆寫自動重排。
- 舊版行政區中位的 `match3a_raw.json` 別混用：新選池後必重跑 match3a。
- 交付前必抽檢分母極值：`grep -o "實價中位 [0-9.]* 萬" | sort -n` 看頭尾，超出當市住宅合理帶（約 12~50 萬/坪）即回查原始件。

## HTML 版交付（僅 Ed 明確指定 html 時；標準 3A/3B/3C 檔仍純 txt）
- 表格型 HTML：sticky 表頭＋stripe、591 代碼超連結、每件 `<details>` 展開列附附近同型實價 top3（地址/年月/坪/每坪/總價/距離）＋分母中位與 lv；口徑、查核統計（查幾件、有/無/未確認各幾件）放頁首 note 區塊。產出器正典 `tsmc5/html_meng_land.py`（denom3＋cases_meng 直接重用，排序採上段分帶規則）。

## PDF 版交付（Ed 指定 pdf／要求連結可點擊時）
- 要「可點擊轉瀏覽器」就別走 txt→PDF 或圖片印刷——reportlab Paragraph 用 `<link href="URL">文字</link>` 產生真實 URL annotation（代碼與完整網址列各掛一個）。版式正典：Ed 11-06 定案**項目區塊式**（每件獨立區塊：標題行＋數據行＋比率行，實價與租賃參考**逐筆各佔一行**、禁分號串接，買賣實價行附案號）＝`tsmc5/pdf_meng_land4.py`／`pdf_d3d2.py`（持久副本 ~/Task3/scripts/tsmc5/）；pdf_meng_land2.py 為舊清單式。內容口徑與 txt 版完全相同。
- **租賃參考欄（增列需求正典）**：每件加 2km 內同建物形態租賃實價 5 筆，資料源＝`~/.hermes/cache/geo_pool/ks_rent.pkl`（建法與階梯見 moi-real-price-open-data.md『租賃全量』段）；**池內單位 rent=元/月、unit=元/坪·月（非萬）**——當萬渲染差一萬倍，顯示『月租 X 元（Y 元/坪・月）』；每筆顯示 門牌｜出租型態・房數｜坪×月租（每坪月租）｜登錄年月｜距離・形態，依距離近→遠；格線索引 int(lat*25)±2 格預篩再 haversine 終濾。
- 字型：WSL 系統無 CJK 字型（fc-list 空），直接用 Windows 字型碟——`TTFont('MSJH','/mnt/c/Windows/Fonts/msjh.ttc',subfontIndex=0)`，粗體 msjhbd.ttc；reportlab 嵌入字型後成品在無字型檢視器也正常顯示。
- **MSJH 缺字型守門**：非 BMP emoji（🔥⭐級）與 U+2190–2BFF 符號（含 ≤ ⭐ ✦ 與各雜項）以 MSJH 渲染＝空白方框、extract_text 出 NUL。所有送進 Paragraph/canvas.drawString 的字串先過 esc 過濾（保留 `' '<=ch<'\uffff'` 且剔除 0x2190–0x2BFF）；591 標題自帶大量 emoji，頁尾 canvas 文字的 ≤/> 符號也要改中文詞。驗收時 `extract_text().count(chr(0))` 必須為 0。
- 執行環境：報告/PDF 工具鏈一律跑 `PY=$(ls -d ~/.hermes/tools/python-*/bin/python3 | head -1)`（reportlab/pypdf/pypdfium2 裝在這裡；系統 python3 沒有）。**目錄名含版號會隨升級變動——一律 glob 取，勿硬寫完整路徑**。該 python 預設無 pip → 先 `python -m ensurepip --upgrade` 再 `python -m pip install reportlab pypdf pypdfium2`。heredoc 型 `python - <<EOF` 可能被安全閘擋（無法掃描腳本）——驗證碼寫成 .py 檔再跑。
- 驗收：pypdf 逐頁數 `/Annots` 的 `/URI` 總數（應＝連結數）＋regex 數物件件數與案號數；pypdf extract_text 全文數區塊關鍵字計數（如『附近租賃參考』＝物件數、租賃筆數＝5N、各放寬標籤計數和＝物件數）；再用 pypdfium2 渲染首頁成 png 目視——extract_text 走 ToUnicode 表，通過不代表嵌入字形正確，渲染才算數。
