# 單一掛牌標的分析：資料端點與比較池取數（591 id 进場）

用戶丟一個 591 掛牌代碼問「值不值得買」時的取數鏈。輸出結構走 SKILL.md §單一建物標的獲利比較。

## 1. 標的明細 — 591 BFF sale detail
```
GET https://bff-house.591.com.tw/v1/web/sale/detail?id=<houseid>
headers: UA + Referer: https://sale.591.com.tw/ + Accept: application/json
```
- query param 是 `id`（不是 houseid）；回傳 top-level JSON，**無 data 包層**。
- 欄位：`ware.floor`/`ware.allfloor`（所在樓/總樓）、`ware.area`（權狀坪，正典）、`ware.price`（萬）、`ware.groundarea`（土地持分坪）、`ware.room/toilet`、`ware.age`（屋齡）、`location.latitude/longitude`（591 pin，直比 lvr 件前先用巷弄門牌 centroid 交叉核對）。
- **描述正文在 top-level `remark`（HTML，需剋標籤）**；`description` 只是 meta 摘要——頂加/鼎佳等措辭只出现在 remark，抓錯欄位會靜默漏Keyword。
- 挂牌天數/重掛史：`posttime`、`sale_online_cnt`；同物件換 id 重掛比對 地址+價格+格局 三項。

## 2. 同街在售比較 — sale/list 的三个坑
```
GET https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid=<市>&sectionid=<區>&firstRow=N&shType=list&sort=1
```
- `limit` 參數 → **404**；分頁只能 firstRow 遞增。
- `keyword` 參數**被靜默忽略**（回傳整個行政區 total）——想找特定街道：grep 本任務/近期 scan jsonl 池，或分页扫完區池再過濾。
- rows 在 `data.house_list`（dict 含 rows/total，**total 是字串**需 int()）；`street_name` 含巷（'合江街55巷'）——比對用子串，不用 ==。
- 廣告件 `is_pro_advertisement` 剔除。
- **同街「收租型」長期滯銷件（posttime 數月未售）＝價格抵抗證據**，直接支撐議價論述，必查必列。

## 3. 附近實價 — lvr 全量季封 zip（免掃網路）
`/mnt/d/h-data/lvr-cache/season/{民國年}S{季}.zip`（留近 3 年），內含分縣市 CSV：台北市=`a_lvr_land_a.csv`（b台中 d台南 e高雄 f新北 h桃園）。
- 全量格式欄名＝**鄉鎮市區 / 土地位置建物門牌 / 交易標的 / 建物型態 / 都市使用分區 / 總價元 / 單價元平方公尺**——舊欄名（契約區位/區段位）不存在，用錯得到空結果誤判「無資料」。任何格式先印首列 keys 再寫過濾。
- **萬/坪 = 單價元平方公尺 × 3.305785 / 10000**（單價單位是元/㎡，換每坪要乘 3.305785 ㎡/坪。⚠×0.3025 是面積 m²→坪的係數，誤用於單價會縮小 10.93 倍且不報錯——交付前任取一笔用 總價÷坪 驗算）。街廓圈選＝鄉鎮市區相等 AND 門牌子串含路名/巷。
- 直比錨點：**同路不同號、同樓層带（如 3F vs 3F）**逐筆列，比全街中位有力。

## 4. 目前招租租金 — Task5A 現掃池
`~/Task5/data/t5a/rent_live_pool.jsonl`（用前先查新鮮度）。keys: id,addr,rent,kind,layout,floor,ping,lat,lng。`kind` 值是 **'獨立套房'/'整層住家'**（無 '套房'）；以標的 pin Haversine 圈 800m，套房租金乘數＝掛牌房間數；引用時附 `https://rent.591.com.tw/<id>`。毛報酬＝月租×12÷總價；淨再扣空置+修繕（SKILL.md 兩情境投報）。

## 5. 捷運距離
站檔：`~/CommonTasks/mrt/mrt_stations.csv`（正典）或 `~/Task6/data/6a/stations6a.json`。缺站補查 zh.wikipedia API 時**必帶 User-Agent header**（無 UA 403）。

## 6. 都更快查
UA115 池 `/mnt/d/h-data/ur-pool/UA115_修訂115第一階段/ua115_p1_areas.json` walk 字串找路段命中；未命中＝「短期都更是故事不是題材」，如實寫。

## 7. 直體注意
- 解釋器分工：591 BFF 端點（detail/list）以**帶 `requests` 的解釋器**抓取成功過；toolchain python 無 requests 且同端點 urllib 會被拒——管線分兩段：抓取段用有 requests 的解釋器落 raw json，處理段再交 toolchain python（pyproj/reportlab/pypdf）。
- 45年+老屋：貸款年限/成數縮減要寫進風險；「N房N衛」與權狀格局是否相符為貸前提，列尽調。
