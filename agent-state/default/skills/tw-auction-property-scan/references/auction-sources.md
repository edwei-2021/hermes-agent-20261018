# 法拍非官方來源登記（2026-12 探路實測）

**探路配方**（單發低頻 urllib，一站 robots.txt＋一頁）：robots 200 但頁面 403＝WAF 牆；頁面 <50KB 且含 `__NUXT__`∕`__NEXT_DATA__`＝JS 殼；含 `ld+json`＝靜態有結構化資料；價值关键词计数看 拍定∕底價∕點交∕lat。

| 來源 | robots | 頁面 | 價值∕注意 |
| --- | --- | --- | --- |
| treelazy.com 樹懶法拍 | 僅禁帶參 URL→**走純路徑清單頁** | 200∕靜態 300KB | 全國全狀態（待拍∕應買∕拍定∕停拍）＋**TGOS 門牌座標**，直接餵 geo∕看門狗 |
| toestate.tw | 僅禁 account∕api | 200∕靜態 1.1MB | 房屋＋純土地∕市價折價∕拍定——舊管線已用，轉正 |
| topestate.com.tw TOP法拍 | 未禁 | 200∕靜態 225KB | **停拍原因欄（撤回執行∕未合法送達）稀缺**；僅中投彰雲 coverage，補充源 |
| auctiontw.com∕toro591.com∕auction.591.com.tw | **Disallow: ／全站** | — | 政策明確禁止→**不掃**（灰色地帶停，除非 Ed 逐源裁決） |
| funwoo.com | 頁面未禁但 13KB JS 殼∕/api 被禁 | — | 灰色，擱置 |
| howbuy.com.tw | 連線 timeout | — | 之後重試 |

**官方缺口＝我方池定位**：司法院開放資料僅 22892∕22893 兩集，**22893 拍定只留近三個月**→ L1 法拍池價值＝**拍定歷史累計池**（每日抓、歷史永久留存），第三方站都取代不了。行政執行署 tpkonsale（行政執行）∕台灣金融資產服務 tfasc（委託變賣）＝尚未涵蓋的官方線。

**入池規則**：主鍵 `<源>:<案號>` 每源各一列；拍定價∕狀態多源交叉核對；同物件 crosswalk 在 L4。新來源一律走 tw-property-listing-scan 的 `references/new-source-gate.md` 八站流程。
