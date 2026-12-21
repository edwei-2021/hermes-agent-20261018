# 新來源進駐閘（八站流程＋頻率上限＋源級主鍵）

**八站流程**（任何一站不過就停在該站，不退回也不硬闖）：
1. 登記：registry 草條目
2. 合規預檢：robots∕ToS 可讀才進；不可讀∕灰色→**停，問 Ed**
3. 技術探路（配方見下）
4. 適配器＋norm 詞彙表 `lexicon/<源>.yaml`（建物型態∕狀態∕價格單位對應）
5. 試撈：小樣本
6. 品質閘：欄位完整率≥95%∕座標命中≥80%∕與現有源交叉抽核 30 件人工覆核
7. 轉正：registry 條目＋正式排程＋bucket 費率配置
8. 持續監控：來源健康度∕breaker∕週報告

（數字為提議預設，待 Ed 逐條確認）

**頻率預設∕硬上限**（執行點在 egressd source profile，上層無法繞過）：
- 試撈期：每日 1 次∕0.2 req∕秒∕≤200 頁∕日
- 轉正後掃描：每日 1 次∕0.3 req∕秒；**硬上限（未經 Ed 逐源准不得超）：1 req∕秒∧10,000 頁∕日**
- 看門狗單物件：預設每日 2 次∕上限 4 次
- crawl-delay∕源方明示限制優先於上表；429∕封鎖→breaker 自動降速休兵。定位＝對任何源都是低流量訪客，這是政策不是調參數

**源級主鍵∕L1 標示**：`<源>:<id>` 每源各一列（不在 L1 合併同物件）→ 源失敗時 removal 範圍只有自己，才守得住「抓取失敗≠下架」；同物件 crosswalk 屬任務判斷，放 norm 層、以 relations 池存放；來源欄＝列內容的一部分，走既有 revision diff，**L1 schema 零遷移**。

**探路配方**：單發低頻 urllib GET robots.txt＋一頁頁面。robots 200∕頁面 403＝WAF 牆（→playwright＋低費率，參考信義處理法）；頁面 <50KB 且含 `__NUXT__`∕`__NEXT_DATA__`＝JS 殼；含 `ld+json`＝靜態∕有結構化資料。

**正常售來源探路結果（2026-12）**：
- 永慶 buy.yungching.com.tw∕永義 buy.yungyi-house.com.tw（**兩家不同公司，別混**）：robots 未禁∕靜態渲染∕ld+json∕ID 穩定 → 先進試撈批
- 樂屋 rakuya.com.tw：robots 未禁掛牌路徑，但詳情頁對普通 requests 403＝WAF → 第二批（playwright∕慢速）
- 樂居 leju.com.tw：robots.txt 本身 403＝政策不可讀 → **灰色，停，等 Ed 裁決**（獨有价值＝建物級資料：歷史實價∕管理費）

法拍來源登記見 tw-auction-property-scan `references/auction-sources.md`。
